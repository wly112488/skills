# 共用 Skills

全部 75 个 Skill 原件统一保存在 `.agents/skills/`。在需要使用它们的环境中检出这个仓库，用运行 Codex 的用户执行 `bash /实际检出路径/agent-skills/link-skills.sh`。脚本会为每个 Skill 建立用户级符号链接，重复执行时保留已有链接，遇到同名冲突会停止。

目录可发现不代表功能已验证。statechart、show-me-your-work、make-bot-ui、wechatpay-payment-integration 此前未通过 ChatGPT 安装审查，使用前请检查内容和依赖。
