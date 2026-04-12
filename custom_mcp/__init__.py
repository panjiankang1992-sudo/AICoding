# 全局注入 logger，整个项目任何地方都能用
from custom_mcp.log.logger import logger
globals()['logger'] = logger