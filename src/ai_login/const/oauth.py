import re

# What an OAuth `error` parameter looks like, e.g. access_denied.
ERROR_CODE_PATTERN = re.compile(r"[a-z_]{1,64}")
