# 本机飞书 CLI

- 授权和云文档操作使用 WSL Ubuntu 中 jiaxing 已安装的 `lark-cli`。在 WSL 直接运行，PATH 找不到时用 `/home/jiaxing/.local/share/npm/bin/lark-cli`。
- 在 Windows PowerShell 使用 WSL 登录 shell，例如 `wsl.exe -d Ubuntu -- bash -lc 'lark-cli --version'`。复用 `/home/jiaxing/.lark-cli` 的现有配置和凭据。禁止复制凭据或初始化独立的 Windows 配置。
- 飞书 App 或 MCP 工具缺失时，先验证本机 CLI 是否可用。根据实际错误处理。用户请求授权或目标操作返回认证、身份或 scope 错误时，读取[身份与权限](lark-shared-identity-and-permissions.md)。
