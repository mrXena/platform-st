# platform-st

[STM32 平台适配](stm32/README.md) · [package.toml](stm32/package.toml)

安装后可在 `platform/README.md` 离线阅读平台文档。示例使用 `main`，正式工程建议固定完整提交 ID。

在支持 `package` 命令的 [mrX](https://github.com/mrXena/mrX) 根目录执行：

```bash
python scripts package install https://github.com/mrXena/platform-st.git --ref main --path stm32
python scripts package status st,stm32 --check
```

切换平台前，先执行 `python scripts package uninstall st,stm32`。
