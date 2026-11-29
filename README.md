# 📘 CTP 极速量化交易框架 (Python & C++ DLL) 开发与使用白皮书

**版本**：v2.0
**适用环境**：Windows 64位系统 / Python 3.8+ / CTP API (SimNow/实盘)
**交流 QQ 群**：`145993013`
**微信公众号**：`投图匠` （关注获取底层源码解析、高阶指标库与实战策略）

---

## 📌 一、 框架底层架构设计解析

本框架采用 **C++ 核心引擎 + Python 上层策略引擎** 的混合双打架构。

1. **底层 C++ (`ctp.dll`)**：
   - **高频响应**：直接使用 CTP 原生 C++ 接口，处理高频 Tick 数据无 GIL 锁限制。
   - **内存账本与多线程安全**：底层封装了账户资金解耦、多口径盈亏计算（历史真实成本 vs 结算口径）、夜盘缓存兜底防漏算，以及多终端成交后的持仓重查防超卖。
   - **Renko 砖型与 K 线合成**：原生提供 1 秒到日线级别的 K 线合成，以及多宽度 Renko 砖型图生成。
2. **上层 Python (`CtpApp.py`)**：
   - 通过 `ctypes` 的 `CFUNCTYPE` 接收底层回调，使用队列 (`queue.Queue`) 做线程安全的事件分发。
   - 提供面向对象的 `Strategy` 基类，内置大量高频指标算法（均线、MACD、KDJ等），支持**多策略并行与仓位账本隔离**。

---

## 🚀 二、 环境配置与连接初始化

### 2.1 目录结构规范
在运行任何策略前，请确保工作目录如下：
```text
/your_project
 ├── ctp.dll           # C++ 编译出的核心引擎 (必须存在)
 ├── config.ini        # CTP 账号配置文件 (推荐)
 ├── CtpApp.py         # Python 框架核心文件
 └── my_strategy.py    # 你的交易逻辑
```

### 2.2 `config.ini` 标准配置
如果使用 SimNow 模拟盘，或不想在代码中硬编码账号，请在 `config.ini` 中按如下格式填写：
```ini
broker_id=9999
user_id=你的资金账号
password=你的密码
td_addr=tcp://182.254.243.31:40001
md_addr=tcp://182.254.243.31:40011
app_id=simnow_client_test
auth_code=0000000000000000
license_key=你的授权码(实盘可填)
```

### 2.3 程序生命周期初始化
```python
from CtpApp import CtpApp

# 1. 实例化应用 (默认自动读取 config.ini)
app = CtpApp()

# 2. 如果需要强制覆盖配置，可以使用 InitEx 动态传入：
# app.init(
#     broker_id="9999", user_id="123456", password="123456",
#     app_id="simnow_client_test", auth_code="0"*16,
#     td_addr="tcp://182.254.243.31:40001", md_addr="tcp://182.254.243.31:40011"
# )

# 3. 注册回调、启动策略...

# 4. 阻塞运行并监听回调
app.run()
```

---

## 💻 三、 基础事件回调 (Event-Driven API)

如果不使用复杂的 `Strategy` 类，你可以直接通过 `@app.on_xxx()` 装饰器接收底层原生数据流。

### 3.1 行情订阅回调
```python
# 1. 订阅 Tick 数据 (L1行情)
@app.on_tick("rb2701")
def on_tick(m):
    print(f"收到 tick: {m['instrument_id']}, 最新价: {m['last_price']}")

# 2. 订阅 K线数据 (支持 1/3/5/10/15/30秒, 1/3/5/15/30分, 1小时, 日线)
from CtpApp import KlineCycle
@app.on_bar("rb2701", KlineCycle.MIN1) # 订阅1分钟K线
def on_bar(m):
    print(f"收到K线: {m['symbol']}, O:{m['open']}, C:{m['close']}, Vol:{m['volume']}")

# 3. 订阅 Renko 砖型图 (指定砖块大小 = n个Tick)
@app.on_renko("rb2701", 5) # 每5跳生成一块砖
def on_renko(m):
    print(f"收到砖块: {m['symbol']}, 方向:{m['direction']}, 收盘:{m['close']}")
```

### 3.2 交易与账户回调
```python
# 1. 账户资金变动 (包含动态权益、持仓盈亏等)
@app.on_account()
def on_account(m):
    print(f"账户权益: {m['dynamic_equity']}, 持仓盈亏: {m['position_pnl']}")

# 2. 订单状态回报 (报单、撤单、成交)
@app.on_order()
def on_order(m):
    print(f"订单回报: {m['instrument_id']}, 状态: {m['order_status']}")

# 3. 单合约持仓变动
@app.on_pos("rb2701")
def on_pos(m):
    print(f"螺纹多单浮盈: {m['long_floating_pnl']}")

# 4. 全量持仓列表 (资金变动后触发)
@app.on_poslist()
def on_poslist(m):
    for pos in m.get("data", []):
        print(f"合约: {pos['symbol']}, 多头: {pos['long_volume']}手")
```

---

## 🛠️ 四、 高阶策略封装 (Strategy 模式)

框架提供了一个面向对象的 `Strategy` 基类，彻底解决多合约、多策略混跑时的**仓位隔离**问题。

### 4.1 策略开发模板
```python
from CtpApp import CtpApp, Strategy, objtype, cycle

class MyTrendStrategy(Strategy):
    name = "Trend_Breaker"           # 全局唯一策略名，用于账本隔离
    codelist = ['rb2701', 'i2701']   # 策略关注的合约列表
    objtype = objtype.bar            # 事件驱动源：K线
    cycle = cycle.Min5               # 周期：5分钟
    
    def on_init(self):
        # 策略启动时的初始化逻辑 (可省略)
        print("策略初始化完成")

    def on_bar(self, bar, tick=None):
        code = bar['symbol']
        px = bar['close']
        
        # 获取该策略在此合约上的独立仓位账本
        pos = self.get_pos(code)
        lq = pos['pos_long']         # 多头持仓
        sq = pos['pos_short']        # 空头持仓

        # 获取历史K线 (默认取100根)
        bars = self.get_bars(code, self.cycle, 100) 
        if len(bars) < 30: return    # 数据不足不交易
        
        # 交易逻辑：内置指标计算 (以 20/60 均线为例)
        ma20 = self.MA(bars, 20)
        ma60 = self.MA(bars, 60)
        
        # 金叉买入
        if ma20[-1] > ma60[-1] and lq == 0:
            if sq > 0: 
                self.buy_close(code, sq, px)  # 先平空
            self.buy_open(code, 1, px)        # 再开多
        # 死叉卖出
        elif ma20[-1] < ma60[-1] and sq == 0:
            if lq > 0:
                self.sell_close(code, lq, px) # 先平多
            self.sell_open(code, 1, px)       # 再开空
```

### 4.2 多策略并行机制
框架底层通过 `strategy_id` 区分不同策略的虚拟持仓，不会互相干扰：
```python
if __name__ == "__main__":
    app = CtpApp()
    
    # 实例化多个策略，同时运行
    MyTrendStrategy(app)
    MyRenkoStrategy(app)  # 另一个策略
    
    app.run()
```
> **提示**：如果直接使用 `@app.on_tick()` 等装饰器编写，且想拥有独立的仓位管理，可以使用 `with app.strategy("策略名称"):` 上下文环境。

---

## 📊 五、 内置技术指标库 (Indicators)

继承自 `Strategy` 的类，自带高效能 C 语言级别运算的指标库，返回结果均为与 `bars` 等长的 `list`：

| 指标名 | 调用方式 | 返回值说明 |
| :--- | :--- | :--- |
| **简单移动平均** | `self.MA(bars, 20)` | `[float, ...]` |
| **指数移动平均** | `self.EMA(bars, 20)` | `[float, ...]` |
| **MACD** | `self.MACD(bars, 12, 26, 9)` | `(DIF, DEA, HIST)` 元组 |
| **KDJ** | `self.KDJ(bars, 9, 3, 3)` | `(K, D, J)` 元组 |
| **RSI** | `self.RSI(bars, 14)` | `[float, ...]` |
| **BOLL** | `self.BOLL(bars, 20, 2)` | `(MID, UPPER, LOWER)` 元组 |
| **ATR** | `self.ATR(bars, 14)` | `[float, ...]` |

---

## 🛡️ 六、 交易风控与底层特性

1. **真实均价与动态权益**
   框架底层对 CTP 数据做了深度清洗。单合约展示的均价使用的是**历史绝对成本**（与快期等软件对齐），而账户动态权益则是基于**昨结存与实时浮盈**的精确计算公式，不会因为跨日或夜盘无行情而产生资金跳空。
2. **报单与平仓限制**
   请确保调用正确的平仓函数（`buy_close` 平空，`sell_close` 平多）。底层自动识别上期所与普通商品期货的平今/平昨规则。
3. **多终端同步**
   如果你的账号在手机上被手动平仓，本框架一旦接收到本终端的成交回报，会主动触发 CTP 账户与持仓的 **全量重查**，确保本地账本与交易所绝对一致。

---

## ❓ 七、 常见问题 (FAQ)

**Q1: 为什么打印出来的 K 线数据里没有成交量？**
A: 第一次订阅时，历史 K 线可能在极短时间内返回，`volume` 字段可能有瞬间空值。Tick 合成的实时 K 线会补齐。

**Q2: 策略同时运行多个合约时，会不会乱发单？**
A: 不会。`Strategy` 基类内部维护了基于 `(strategy_id, symbol)` 的字典账本，`buy_open`、`sell_close` 等接口只会修改对应合约的仓位状态。

---

📢 **更多深入实战技巧、C++底层源码拆解、高频策略分享：**
👉 欢迎加入 QQ 交流群：**`145993013`**
👉 微信搜索并关注公众号：**`投图匠`**#   C t p A p p 
 
 
