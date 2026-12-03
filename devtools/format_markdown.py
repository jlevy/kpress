# /// script
# requires-python = ">=3.10,<4"
# dependencies = [
#     "flowmark==0.8.0",
#     "marko==2.2.3",
#     "pathspec==1.1.1",
#     "regex==2026.6.28",
#     "strif==3.1.0",
#     "tomli==2.4.1; python_version < '3.11'",
#     "typing-extensions==4.15.0",
# ]
# [tool.uv]
# exclude-newer-package = { flowmark = false }
# ///
"""Run the pinned Flowmark CLI from its separately audited script environment."""

import runpy

if __name__ == "__main__":
    _ = runpy.run_module("flowmark.cli", run_name="__main__")
