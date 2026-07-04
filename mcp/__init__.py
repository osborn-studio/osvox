"""VOXAGENT MCP tool server package.

NOTE ON NAMING: this local package is named `mcp`, the same name as the
upstream Model Context Protocol Python SDK (`pip install mcp`). That SDK is
NOT a dependency of this project (see mcp/voxagent_server.py for why), but if
it is ever installed in the same environment, this local package will shadow
it for any import done from a working directory where this package's parent
is on `sys.path` first (which is the normal case when running this repo's
own code/tests). `mcp/voxagent_server.py` never does a bare `import mcp` for
this reason — see the comment at the top of that module.
"""
