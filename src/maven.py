"""Read Maven POM files without package managers."""
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from urllib.request import urlopen

from src.config import NAME, VERSION

TIMEOUT = 15
MAX_EXPANSIONS = 30
PROPERTY = re.compile(r"\$\{([^}]+)\}")


@dataclass(frozen=True)
class Model:
    """Effective properties, managed versions and dependencies."""
    props: dict
    managed: dict
    deps: tuple


def read_pom(repository, coordinate):
    """Download and parse POM for exact coordinates."""
    group, artifact, version = coordinate.split(":")
    if not re.fullmatch(f"{NAME}:{NAME}:{VERSION}", coordinate):
        raise ValueError(f"Invalid coordinates: {coordinate}")
    url = (f"{repository.rstrip('/')}/{group.replace('.', '/')}/"
           f"{artifact}/{version}/{artifact}-{version}.pom")
    with urlopen(url, timeout=TIMEOUT) as response:
        root = ET.fromstring(response.read())
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    return root


def field(node, name, default=""):
    """Get a child element's text."""
    return (node.findtext(name) or default).strip()


def expand(value, props):
    """Expand Maven property references."""
    for _ in range(MAX_EXPANSIONS):
        result = PROPERTY.sub(lambda m: props.get(m[1], m[0]), value)
        if result == value:
            return result
        value = result
    raise ValueError("Property expansion cycle")


def dependency(node, props, managed):
    """Read dependency name, version, scope and optional flag."""
    group = expand(field(node, "groupId"), props)
    artifact = expand(field(node, "artifactId"), props)
    key = f"{group}:{artifact}"
    version = expand(field(node, "version", managed.get(key, "")), props)
    scope = expand(field(node, "scope", "compile"), props)
    optional = expand(field(node, "optional"), props) == "true"
    return key, version, scope, optional


class MavenRepository:
    """Cache POM models and resolve inherited properties and versions."""

    def __init__(self, repository, reader=read_pom):
        self.repository = repository
        self.reader = reader
        self.cache = {}
        self.active = set()

    def model(self, coordinate):
        """Read a model once and detect parent/import cycles."""
        if coordinate in self.cache:
            return self.cache[coordinate]
        if coordinate in self.active:
            raise ValueError(f"POM inheritance cycle: {coordinate}")
        self.active.add(coordinate)
        try:
            root = self.reader(self.repository, coordinate)
            result = self.build(root, coordinate, self.parent(root))
            self.cache[coordinate] = result
            return result
        finally:
            self.active.remove(coordinate)

    def parent(self, root):
        """Load a parent POM when present."""
        node = root.find("parent")
        if node is None:
            return Model({}, {}, ())
        keys = ("groupId", "artifactId", "version")
        return self.model(":".join(field(node, key) for key in keys))

    def build(self, root, coordinate, parent):
        """Combine parent and child POM metadata."""
        group, artifact, version = coordinate.split(":")
        props = dict(parent.props)
        props.update({"project.groupId": group, "project.artifactId": artifact,
                      "project.version": version, "pom.version": version,
                      "pom.groupId": group, "pom.artifactId": artifact})
        props.update({n.tag: n.text or ""
                      for n in root.findall("properties/*")})
        managed = dict(parent.managed)
        path = "dependencyManagement/dependencies/dependency"
        for node in root.findall(path):
            key, ver, scope, _ = dependency(node, props, managed)
            if scope == "import" and field(node, "type") == "pom":
                managed.update(self.model(f"{key}:{ver}").managed)
            elif ver:
                managed[key] = ver
        deps = {item[0]: item for item in parent.deps}
        for node in root.findall("dependencies/dependency"):
            item = dependency(node, props, managed)
            deps[item[0]] = item
        return Model(props, managed, tuple(deps.values()))

    def neighbors(self, coordinate):
        """Return required compile/runtime dependencies with versions."""
        result = []
        for key, version, scope, optional in self.model(coordinate).deps:
            if optional or scope not in ("compile", "runtime"):
                continue
            if not re.fullmatch(VERSION, version):
                raise ValueError(f"Unsupported version: {key}:{version}")
            result.append(f"{key}:{version}")
        return result
