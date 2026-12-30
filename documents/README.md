# platform-st 文档

先按芯片系列选择 HAL 和 CMSIS，再核对时钟回调、GPIO 复用和 DMA 分配。

## 包与接入指南

| 包名 | 包目录 | 安装后的说明 |
|---|---|---|
| [st,stm32](../stm32/README.md) | `stm32` | `platform/README.md` |

## 安装与验证

在 mrX 根目录执行。示例使用 `main`，可复现构建请将它替换为完整提交 SHA。

```bash
python scripts package install https://github.com/mrXena/platform-st.git --ref main --path stm32
python scripts package status st,stm32 --check
```

从源码仓库运行测试，参见 [CI 说明](../ci/README.md)。更多命令见 [mrX 包管理](https://github.com/mrXena/mrX/blob/develop/documents/scripts/package/package.md)。
