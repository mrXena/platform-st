# platform-st

<p align="left">
  <a href="https://github.com/mrXena/platform-st/stargazers"><img src="https://img.shields.io/github/stars/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Stars" alt="GitHub stars"></a>
  <a href="https://github.com/mrXena/platform-st/network/members"><img src="https://img.shields.io/github/forks/mrXena/platform-st?style=flat-square&logo=github&label=GitHub%20Forks" alt="GitHub forks"></a>
  <a href="https://github.com/mrXena/platform-st/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/mrXena/platform-st/ci.yml?branch=main&style=flat-square&label=CI" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-blue?style=flat-square" alt="License"></a>
  <img src="https://img.shields.io/badge/Language-C99-00599C?style=flat-square" alt="Language">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
</p>

简体中文 | [English](README_en.md)

**platform-st** 是面向 STM32 Cortex-M 工程的 [mrX](https://github.com/mrXena/mrX) 平台包，沿用 STM32Cube 工程的启动文件、时钟树与 HAL，通过 HardTree 描述并实例化由 mrX 管理的外设。

## 架构概览

```text
  +-------------------------------------------------------------------+
  |           Your STM32 Application (CubeMX / Startup / HAL)         |
  +---------------------------------+---------------------------------+
                                    | Call API / mr_user_init()
                                    v
  +-------------------------------------------------------------------+
  |                      mrX Framework Core                           |
  |              kernel / libc / drivers / fs / components            |
  +---------------------------------+---------------------------------+
                                    | mr_port_* & driver ops
                                    v
  +-------------------------------------------------------------------+
  |                platform-st (installed to platform/)               |
  |  +--------------------------+----------------------------------+  |
  |  | port/                    | drivers/                         |  |
  |  | SysTick / DWT / IRQ /Log | HardTree -> peripheral instances |  |
  |  +--------------------------+----------------------------------+  |
  +---------------------------------+---------------------------------+
                                    |
                                    v
  +-------------------------------------------------------------------+
  |                    STM32Cube HAL + CMSIS                          |
  +-------------------------------------------------------------------+
```

## 核心特性

- **低侵入 Cube 接入**：保留原有 STM32Cube 启动文件、时钟树、型号宏、HAL 模块配置与 CMSIS 头文件路径，无需迁移工程结构。
- **完整系统端口**：SysTick 推进系统节拍；支持 DWT 的内核可启用高分辨率计时（`MR_USE_CLOCK_HIRES`）。
- **片上外设驱动**：覆盖 GPIO / EXTI、UART、I2C、SPI、ADC、DAC、DMA、定时器、PWM、独立看门狗（IWDG）、Flash 与 Ethernet。
- **硬件解耦配置**：通过 HardTree（`.hts`）绑定外设实例与板级时钟/中断回调，不同板卡可复用同一份驱动代码。
- **型号限制说明**：Flash 后端要求 128 位 quadword 编程与扇区擦除；ETH 后端依赖带 `DMACSR` 的 MAC 与匹配的 HAL。

## 目录结构

```text
platform-st/
├── stm32/
│   ├── package.toml       # 安装清单（包名 st,stm32）
│   ├── README.md          # 随包安装的 STM32 移植手册（安装后为 platform/README.md）
│   ├── include/platform/  # Kconfig、mr_platform.h、mr_stm32_tim.h
│   └── platform/          # platform.c、port/ 与片上外设驱动实现 drivers/
├── documents/             # 仓库文档入口
├── ci/                    # SDK 编译脚本、板级样例与本地验证入口
└── LICENSE                # Apache-2.0 许可证
```

## 快速开始

- **前置条件**：Python 3.11+、Git、已有 STM32Cube HAL 工程（以及目标交叉工具链）。
- **执行位置**：第 1～4 步在 **`mrX/` 根目录**执行；一个工程只能安装一个平台包，切换平台前先卸载原平台（`python scripts package uninstall <旧包名>`）。

### 1. 安装主机工具依赖

```bash
python -m pip install -r scripts/requirements.txt
```

### 2. 安装 STM32 平台包

```bash
python scripts package install https://github.com/mrXena/platform-st.git --ref main --path stm32
```

> 团队或正式工程可将依赖写入 `packages.toml`（建议将 `main` 替换为已验证的提交 SHA），后续只需执行 `python scripts package sync`：
>
> ```toml
> [packages]
> "st,stm32" = { git = "https://github.com/mrXena/platform-st.git", path = "stm32", ref = "main" }
> ```

### 3. 配置 Kconfig

打开交互式配置并生成 `include/mrX/mr_config.h`：

```bash
python scripts kconfig
```

重点检查以下选项：

- `MR_CFG_STM32_HAL_HEADER`：修改为工程实际使用的 HAL 头文件（如 F407 填 `stm32f4xx_hal.h`）。
- 按需启用所需外设驱动（如 `MR_USE_DRIVER_GPIO`）。
- 若芯片内核无 DWT（如部分 Cortex-M0/M0+），关闭 `MR_USE_CLOCK_HIRES`。

### 4. 描述板级外设并生成头文件

在板级 `board.hts` 根节点下添加需要由 mrX 管理的外设节点（以 [f407.hts](ci/stm32/f407.hts) 的 GPIOA 为例）：

```dts
gpio_a: gpio-a {
    /* 绑定 STM32 GPIO 驱动，并在早期阶段自动初始化 */
    compatible = "st,stm32-gpio";
    status = "early";
    /* HAL 端口句柄与板级时钟使能函数 */
    st,gpiox = GPIOA;
    st,clken = board_gpioa_clock_enable;
    /* EXTI0 中断入口 */
    st,irq-handler-0 = EXTI0_IRQHandler;
};
```

编译硬件树并生成 `mr_hardgen.h`：

```bash
python scripts htc -i board.hts --require-binding --strict-bindings
```

完整板级样例可参考：[f103](ci/stm32/f103.hts) · [f407](ci/stm32/f407.hts) · [h563](ci/stm32/h563.hts) · [h743](ci/stm32/h743.hts)。

### 5. 纳入应用构建与链接段

- 将 `<mrX>/include` 加入头文件搜索路径，把框架及安装后 `platform/` 下的 `.c` 源码加入工程直接链接（不要先打成静态库，否则注册段会被丢弃）。
- 使用 **GNU ld** 时，对工程链接脚本执行（Keil MDK / armlink 无需此步骤）：

```bash
python scripts sections -i <linker_script>.lds
```

### 6. 在应用中启动框架

在 `HAL_Init()` 和 `SystemClock_Config()` 之后调用一次 `mr_user_init()`：

```c
#include <mrX.h>

int main(void) {
    /* 1. 完成 Cube HAL 与板级时钟初始化 */
    HAL_Init();
    SystemClock_Config();

    /* 2. 初始化 mrX 平台、内核服务与注册的 initcall */
    mr_user_init();

    /* 3. 进入应用主循环 */
    while (1) {
    }
}
```

> **提示**：平台已提供 `HAL_IncTick()`，请确认 SysTick 中每个 HAL 节拍只调用一次；使用 EXTI 时确认对应 `EXTIx_IRQHandler` 只有一份实现。

## 常见问题

- **找不到 `stm32xxxx_hal.h`**：这是默认占位值，请在 Kconfig 中将 `MR_CFG_STM32_HAL_HEADER` 改为实际头文件并检查 HAL 头文件路径。
- **节拍翻倍或停滞**：检查 SysTick 中对 `HAL_IncTick()` 的调用次数；无 DWT 内核需关闭 `MR_USE_CLOCK_HIRES`。
- **切换平台失败**：先执行 `python scripts package uninstall st,stm32`，并同步更新 `packages.toml`。

## 本地验证与 CI

在本仓库根目录执行（需已将 `mrX` 检出到相邻的 `../mrX` 并安装 ARM GCC 工具链）。CI 仅检查目标文件能否与 SDK 编译通过，完整链接与实板运行需在应用工程验证。

```bash
python -m pip install -r ../mrX/scripts/requirements.txt
python ci/run.py --list
python ci/run.py --mrx ../mrX --job f407
```

## 文档导航

| 分类 | 文档 | 说明 |
|:---|:---|:---|
| **平台手册** | [STM32 平台手册](stm32/README.md) · [包文档入口](documents/README.md) | 随包安装的外设说明、属性与使用限制 |
| **外设章节** | [GPIO](stm32/README.md#gpio) · [UART](stm32/README.md#uart) · [SPI 与 I2C](stm32/README.md#spi-与-i2c) · [定时器与 PWM](stm32/README.md#定时器与-pwm) · [ADC 与 DAC](stm32/README.md#adc-与-dac) · [DMA](stm32/README.md#dma) · [Flash](stm32/README.md#flash) · [Ethernet](stm32/README.md#ethernet) · [IWDG](stm32/README.md#iwdg) | 各外设 HardTree 属性、资源占用与限制 |
| **配置与清单** | [Kconfig](stm32/include/platform/Kconfig) · [package.toml](stm32/package.toml) | 平台配置项与安装文件映射 |
| **mrX 框架** | [工程接入](https://github.com/mrXena/mrX/blob/develop/documents/usage.md) · [包管理](https://github.com/mrXena/mrX/blob/develop/documents/scripts/package/package.md) · [平台移植契约](https://github.com/mrXena/mrX/blob/develop/documents/platform/platform.md) | 通用接入流程、包命令与 `mr_port_*` 契约 |
| **验证与 CI** | [测试矩阵与工具链](ci/README.md) · [GitHub Actions](https://github.com/mrXena/platform-st/actions/workflows/ci.yml) | 编译任务列表、本地复现与 CI 状态 |

## 许可证

本项目基于 [Apache-2.0](LICENSE) 许可证开源。
