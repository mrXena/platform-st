# platform-st 文档

先按芯片系列选择 HAL 和 CMSIS，再核对时钟回调、GPIO 复用和 DMA 分配。

## 从哪里开始

| 任务 | 阅读入口 |
|---|---|
| 选择 HAL 头文件、配置 SysTick 和 GPIO 时钟回调 | [核心特性](../README.md#核心特性) · [快速开始](../README.md#快速开始) |
| 核对 DMA、定时器和以太网资源 | [使用说明](../README.md#外设指南) · [常见问题](../README.md#常见问题) |
| 复现 `f407` 任务 | [板级样例](../ci/stm32/f407.hts) · [测试矩阵](../ci/README.md#测试矩阵) · [本地运行](../ci/README.md#本地运行指南) |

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
