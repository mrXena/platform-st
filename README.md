# mrX-platform-st

[STM32 平台适配](stm32/README.md) · [package.toml](stm32/package.toml)

在支持 `package` 命令的 [mrX](https://github.com/Mac-Rsh/mrX) 根目录执行：

```bash
python scripts package install https://github.com/Mac-Rsh/mrX-platform-st.git --ref v1.0.0 --path stm32
python scripts package status st,stm32 --check
```

切换平台前，先执行 `python scripts package uninstall st,stm32`。
