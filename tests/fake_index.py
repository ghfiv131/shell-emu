"""Построение поддельного APKINDEX.tar.gz для офлайн-тестов."""

import io
import tarfile

INDEX_TEXT = """C:Q1abc=
P:app
V:1.0-r0
D:libfoo=1.0-r0 so:libc.musl-x86_64.so.1 so:libbar.so.1 cmd:sh !old-app
p:cmd:app=1.0-r0

P:libfoo
V:1.0-r0
D:so:libc.musl-x86_64.so.1

P:libbar
V:2.0-r1
D:so:libc.musl-x86_64.so.1 libfoo>=1.0
p:so:libbar.so.1=1.0.0

P:musl
V:1.2.5-r4
p:so:libc.musl-x86_64.so.1=1

P:busybox
V:1.36-r0
k:100
p:cmd:sh=1.36-r0

P:dash
V:0.5-r0
k:10
p:cmd:sh=0.5-r0

P:broken
V:1.0-r0
D:so:libmissing.so.1
"""


def make_archive(text=INDEX_TEXT):
    """Вернуть bytes архива tar.gz с файлом APKINDEX."""
    data = text.encode("utf-8")
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        info = tarfile.TarInfo("APKINDEX")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()
