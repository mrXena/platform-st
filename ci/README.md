# platform-st CI 说明

[![CI](https://github.com/mrXena/platform-st/actions/workflows/ci.yml/badge.svg)](https://github.com/mrXena/platform-st/actions/workflows/ci.yml)

`stm32/compile.py` 管理 STM32Cube、HAL、CMSIS 版本和编译选项。`stm32/*.hts` 与 `stm32/board.h` 提供板级样例。使用 ARM GCC 编译平台对象，不链接固件。加 `--upstream-sdk` 可检查官方 SDK 最新版本。

## 测试矩阵

| 任务   | 入口                   | 检查重点                                   |
|--------|------------------------|--------------------------------------------|
| `f103` | [F103](stm32/f103.hts) | 检查旧系列 GPIO、EXTI、Channel DMA 与 IWDG |
| `f407` | [F407](stm32/f407.hts) | 从 GPIO、串口和 Stream DMA 开始核对        |
| `h563` | [H563](stm32/h563.hts) | 检查 H5 HAL 与 GPDMA 配置                  |
| `h743` | [H743](stm32/h743.hts) | 检查 H7 的 GPIO 与 I2C 配置                |

[board.h](stm32/board.h) 只声明板级时钟回调。移植样例时需要在应用中提供实现。编译报错时先核对 [compile.py](stm32/compile.py) 中目标型号、HAL/CMSIS 版本和宏，再检查节点属性。

## 本地运行

从本仓库根目录执行，默认使用相邻的 `../mrX`，可用 `--mrx` 指定其他检出目录。需要 Python 3.11+、Git、框架 `scripts/requirements.txt` 和对应的编译器。测试读取本仓库的工作树，在独立框架快照中安装和构建，包含未提交的改动。

```bash
python ci/run.py --list
python ci/run.py --check
python ci/run.py --mrx ../mrX --job f407 --dry-run
python ci/run.py --mrx ../mrX --job f407
python ci/run.py
```

## GitHub Actions 流水线

PR：`f407, h563`。推送、手动和每日任务：`f103, f407, h563, h743`。定时任务检查官方最新 SDK，其他任务默认固定 SDK，可手动选择 `upstream_sdk`。所有任务在启动时检出 mrX `develop` 的最新提交。复现时可按检出日志中的 SHA 准备框架，再用 `--mrx` 指定路径。工具链和缓存见 [mrX CI](https://github.com/mrXena/mrX/blob/develop/ci/README.md)。

## 排查失败

1. 先用 `--list` 确认任务名，再通过 `--dry-run` 核对框架路径和将要执行的命令。
2. 复现远程失败时，使用日志中的框架提交、工具链版本和同一任务。工作树包含本地修改，必要时同时核对两个仓库的 `git status`。
3. 如果只有每日检查失败，比较该次运行与普通推送使用的依赖版本。保留首条编译或测试错误及其上下文。

返回[文档目录](../documents/README.md) · [仓库首页](../README.md)。
