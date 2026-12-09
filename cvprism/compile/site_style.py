"""Look shared by the pages cvprism publishes (verify page, web portfolio): same colours, same spectrum bar."""
from __future__ import annotations

BASE_CSS = """body{margin:0;background:#EEF1F5;color:#1A2230;font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
.spectrum{height:6px;background:linear-gradient(90deg,#3346C8 0 20%,#2A9D8F 20% 40%,#E9C46A 40% 60%,#F4A261 60% 80%,#E5533D 80%)}
main{max-width:860px;margin:0 auto;padding:36px 22px 60px}
h1{font-size:28px;margin:0 0 4px}
.lede{color:#5A6577;margin:0 0 24px}
a{color:#0052CC}
.muted{color:#5A6577}
"""
