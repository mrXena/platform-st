# platform-st

<p align="left">
  <a href="https://github.com/mrXena/platform-st/stargazers"><img src="https://img.shields.io/github/stars/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Stars" alt="GitHub stars"></a>
  <a href="https://github.com/mrXena/platform-st/network/members"><img src="https://img.shields.io/github/forks/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Forks" alt="GitHub forks"></a>
  <a href="https://github.com/mrXena/platform-st/actions/workflows/ci.yml"><img src="https://github.com/mrXena/platform-st/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-blue?style=flat-square" alt="License"></a>
  <img src="https://img.shields.io/badge/Language-C99-00599C?style=flat-square" alt="Language">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
</p>

简体中文 | [English](README_en.md)

面向 STM32 Cortex-M 工程的 [mrX](https://github.com/mrXena/mrX) 平台包。沿用 Cube 工程的启动文件、时钟树与 HAL，通过 HardTree 指定由 mrX 管理的外设。

[支持范围](#支持范围) · [快速开始](#快速开始) · [外设指南](#外设指南) · [常见问题](#常见问题) · [本地验证与持续集成](#本地验证与持续集成)

## 架构概览

```text
Application -> mrX kernel / driver APIs
                      |
             stm32/platform/
             |-- port/       mr_port_*
             `-- drivers/    HardTree -> peripheral instances
                      |
             STM32Cube HAL + CMSIS
```

## 目录结构

```text
platform-st/
├── stm32/
│   ├── package.toml       # 安装清单
│   ├── README.md          # 随包安装的移植手册
│   ├── include/platform/  # Kconfig + mr_platform.h + mr_stm32_tim.h
│   └── platform/          # platform.c + port/ + drivers/
├── documents/             # 文档目录
├── ci/stm32/              # SDK 编译脚本与板级样例
└── ci/run.py              # 本地测试入口
```

## 支持范围

| 模块       | STM32                                                                                  |
|------------|----------------------------------------------------------------------------------------|
| 时钟       | SysTick 推进系统节拍；支持 DWT 的内核可启用高分辨率计时                                |
| 通信与引脚 | GPIO / EXTI、UART、I2C、SPI、Ethernet                                                  |
| 采样与控制 | ADC、DAC、DMA、定时器、PWM、独立看门狗                                                 |
| 型号限制   | Flash 后端要求 128 位 quadword 编程和扇区擦除；ETH 依赖带 `DMACSR` 的 MAC 和匹配的 HAL |

具体可用资源由芯片型号、封装、SDK 和板级接线决定。可从这些编译样例开始：[f103](ci/stm32/f103.hts) · [f407](ci/stm32/f407.hts) · [h563](ci/stm32/h563.hts) · [h743](ci/stm32/h743.hts)

## 快速开始

### 1. 安装平台包

准备 Python 3.11+、Git 和板级工程。在 mrX `develop` 根目录执行。一个工程只能安装一个平台，切换前先卸载原平台。

```bash
python -m pip install -r scripts/requirements.txt
python scripts package install https://github.com/mrXena/platform-st.git --ref main --path stm32
python scripts package status st,stm32 --check
python scripts kconfig
```

安装后可离线查阅 `platform/README.md`。团队工程可将以下依赖合并到 `packages.toml`，用已验证的提交 ID 替换 `main`，再执行 `python scripts package sync`。

```toml
[packages]
"st,stm32" = { git = "https://github.com/mrXena/platform-st.git", path = "stm32", ref = "main" }
```

### 2. 配置工程与资源归属

1. 在 Kconfig 将 `MR_CFG_STM32_HAL_HEADER` 改成工程实际使用的 HAL 头文件，例如 F407 使用 `stm32f4xx_hal.h`。保留 Cube 的型号宏、HAL 模块配置和 CMSIS 头文件路径。
2. 按实际引脚选择驱动。以 F407 的 GPIOA 为例，`st,gpiox` 指定 `GPIOA`，`st,clken` 指向板级时钟使能函数。使用 EXTI 时确认中断入口只有一份实现。
3. 在 `HAL_Init()` 和 `SystemClock_Config()` 之后调用 `mr_user_init()`。平台提供 `HAL_IncTick()`，SysTick 中每个 HAL 节拍只调用一次。

### 3. 描述外设并构建

下面是 [f407.hts](ci/stm32/f407.hts) 中的 GPIO 节点。启用 `MR_USE_DRIVER_GPIO` 后，将节点加入 `board.hts` 的根节点内，按板级资源调整端口、掩码或回调。

```dts
gpio_a: gpio-a {
    compatible = "st,stm32-gpio";
    status = "early";
    st,gpiox = GPIOA;
    st,clken = board_gpioa_clock_enable;
    st,irq-handler-0 = EXTI0_IRQHandler;
};
```

```bash
python scripts htc -i board.hts --require-binding --strict-bindings
```

把 `include/` 加入搜索路径，将框架和安装后 `platform/` 下的源码纳入同一工程。使用 GNU ld 时，对实际链接脚本执行 `python scripts sections -i <脚本路径>`，保留原有内存布局。

## 外设指南

[STM32 平台手册](stm32/README.md)列出了各外设的 HardTree 属性、资源占用和使用限制。

[GPIO](stm32/README.md#gpio) · [UART](stm32/README.md#uart) · [SPI 与 I2C](stm32/README.md#spi-与-i2c) · [定时器与 PWM](stm32/README.md#定时器与-pwm) · [ADC 与 DAC](stm32/README.md#adc-与-dac) · [DMA](stm32/README.md#dma) · [Flash](stm32/README.md#flash) · [Ethernet](stm32/README.md#ethernet) · [IWDG](stm32/README.md#iwdg)

## 常见问题

- 找不到 `stm32xxxx_hal.h`：这是占位值，检查生成的 `mr_config.h` 和 HAL 搜索路径。
- 节拍翻倍或停滞：检查 SysTick 到 `HAL_IncTick()` 的调用次数。没有 DWT 的内核需关闭 `MR_USE_CLOCK_HIRES`。
- 切换平台前执行 `python scripts package uninstall st,stm32`，并同步更新工程的依赖声明。

## 本地验证与持续集成

使用 ARM GCC 检查上述板级样例和平台源码能否与 SDK 一起编译。CI 只编译目标文件，固件链接、下载和实板运行需在应用工程验证。

在本仓库根目录执行。假设已将 mrX 的 `develop` 分支检出到相邻的 `../mrX`，并安装所需工具链：

```bash
python -m pip install -r ../mrX/scripts/requirements.txt
python ci/run.py --list
python ci/run.py --mrx ../mrX --job f407
```

## 文档导航

- [包与接入文档](documents/README.md)
- [STM32 · 平台手册](stm32/README.md) · [Kconfig](stm32/include/platform/Kconfig) · [package.toml](stm32/package.toml)
- [mrX · 工程接入](https://github.com/mrXena/mrX/blob/develop/documents/usage.md) · [包管理](https://github.com/mrXena/mrX/blob/develop/documents/scripts/package/package.md) · [平台移植契约](https://github.com/mrXena/mrX/blob/develop/documents/platform/platform.md)
- [测试矩阵与工具链](ci/README.md) · [GitHub Actions](https://github.com/mrXena/platform-st/actions/workflows/ci.yml)

## 许可证

[Apache-2.0](LICENSE)
