"""Mermaid and ASCII output."""
import json


def mermaid(graph):
    """Generate Mermaid flowchart with stable node IDs."""
    ids = {node: f"n{i}" for i, node in enumerate(graph)}
    lines = ["flowchart TD"]
    for node, ident in ids.items():
        label = json.dumps(node, ensure_ascii=False)
        lines.append(f"    {ident}[{label}]")
    for node, deps in graph.items():
        lines.extend(f"    {ids[node]} --> {ids[dep]}" for dep in deps)
    return "\n".join(lines)


def ascii_tree(root, graph):
    """Show hierarchy iteratively and mark already expanded vertices."""
    lines, seen = [], set()
    stack = [(root, "", "")]
    while stack:
        node, prefix, branch = stack.pop()
        repeated = node in seen
        label = " [repeat]" if repeated else ""
        lines.append(prefix + branch + node + label)
        if repeated:
            continue
        seen.add(node)
        child_prefix = prefix + ("    " if branch == "\x60-- " else
                                 "|   " if branch else "")
        deps = graph[node]
        for index in reversed(range(len(deps))):
            marker = "\x60-- " if index == len(deps) - 1 else "|-- "
            stack.append((deps[index], child_prefix, marker))
    return "\n".join(lines)
