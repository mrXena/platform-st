# platform-st 本地验证与持续集成

[![CI](https://github.com/mrXena/platform-st/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mrXena/platform-st/actions/workflows/ci.yml)

`stm32/compile.py` 管理 STM32Cube、HAL、CMSIS 版本和编译选项。`stm32/*.hts` 与 `stm32/board.h` 提供板级样例。使用 ARM GCC 编译平台对象，不链接固件。加 `--upstream-sdk` 可检查官方 SDK 最新版本。

## 目录结构

- [ci/run.py](run.py)：将当前工作树传给 [mrX 集成测试入口](https://github.com/mrXena/mrX/blob/develop/ci/integration/run.py)。
- [SDK 编译脚本](stm32/compile.py) · [板级样例](stm32/f407.hts)
- [CI 工作流](../.github/workflows/ci.yml)：选择运行环境、触发条件与测试任务。

## GitHub Actions 流水线

| 触发条件 | 任务 |
|---|---|
| 目标分支为 `main`、`develop` 的 PR | `f407`、`h563` |
| 推送到 `main`、`develop`，或手动运行 | `f103`、`f407`、`h563`、`h743` |
| 每日 UTC 01:02 | 完整矩阵 |

任务在 `ubuntu-24.04` 上检出 mrX `develop`，通过 [setup-ci-python](https://github.com/mrXena/mrX/blob/develop/.github/actions/setup-ci-python/action.yml) 安装框架指定的 Python 和依赖。当前仓库检出到 `out/package/`，工作流从框架根目录调用 `python out/package/ci/run.py --mrx . --job f407`（以 `f407` 为例）。定时任务跟踪官方 SDK，推送和 PR 使用固定版本。手动运行时勾选 `upstream_sdk` 可检查上游版本。

复现时按检出日志中的 SHA 准备框架，用 `--mrx` 指向该目录。工具链和缓存见 [mrX CI](https://github.com/mrXena/mrX/blob/develop/ci/README.md)。

## 测试矩阵

| 任务   | 入口                   | 检查重点                                   |
|--------|------------------------|--------------------------------------------|
| `f103` | [F103](stm32/f103.hts) | 检查旧系列 GPIO、EXTI、Channel DMA 与 IWDG |
| `f407` | [F407](stm32/f407.hts) | 从 GPIO、串口和 Stream DMA 开始核对        |
| `h563` | [H563](stm32/h563.hts) | 检查 H5 HAL 与 GPDMA 配置                  |
| `h743` | [H743](stm32/h743.hts) | 检查 H7 的 GPIO 与 I2C 配置                |

[board.h](stm32/board.h) 只声明板级时钟回调。移植样例时需要在应用中提供实现。编译报错时先核对 [compile.py](stm32/compile.py) 中目标型号、HAL/CMSIS 版本和宏，再检查节点属性。

## 本地运行指南

从本仓库根目录执行，默认使用相邻的 `../mrX`，可用 `--mrx` 指定其他检出目录。需要 Python 3.11+、Git、框架 `scripts/requirements.txt` 和对应的编译器。测试读取本仓库的工作树，在独立框架快照中安装和构建，包含未提交的改动。

```bash
python -m pip install -r ../mrX/scripts/requirements.txt
python ci/run.py --list
python ci/run.py --check
python ci/run.py --mrx ../mrX --job f407 --dry-run
python ci/run.py --mrx ../mrX --job f407
python ci/run.py
```

## 排查失败

1. 先用 `--list` 确认任务名，再通过 `--dry-run` 核对框架路径和将要执行的命令。
2. 复现远程失败时，使用日志中的框架提交、工具链版本和同一任务。工作树包含本地修改，必要时同时核对两个仓库的 `git status`。
3. 如果只有每日检查失败，比较该次运行与普通推送使用的依赖版本。保留首条编译或测试错误及其上下文。

返回[文档目录](../documents/README.md) · [仓库首页](../README.md)。
