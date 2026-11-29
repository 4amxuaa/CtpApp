from CtpApp import CtpApp, DataType, KlineCycle,Strategy
app = CtpApp()                                      # 创建应用实例（不调 init 则读 config.ini）
# @app.on_bar("IM2612", 10)                          # 订阅 IM2612 的 60 秒 K 线（当前注释）
# def dual(m):                                       # 回调函数
    # print(m)                                       # 打印 K 线数据
# @app.on_tick("MO2612-P-5700")                           # 订阅 rb2701 的 3 秒 K 线
# def dual_ma(m):                                    # 回调函数
    # print(m)                                       # 打印 K 线数据
# @app.on_renko("IM2612", 10)                          # 订阅 IM2612 的砖型图，每块砖 10 个 tick
# def on_renko(m):                                     # 砖型图回调函数
    # print(m)                                         # 打印砖块数据
# @app.on_renko("MO2612-P-5700", 5)                  # 订阅 MO2612-P-5700 的 5-tick 砖
# def on_renko(m):                                   # 回调函数
    # print(m)                                       # 打印砖块数据
# @app.on_renko("MO2612-P-5700", 20)                 # 订阅 MO2612-P-5700 的 20-tick 砖
# def on_renko(m):                                   # 回调函数
    # print(m)                                       # 打印砖块数据

# @app.on_pos()                                        # 注册单合约持仓回调（不带参数 = 所有合约）
# def on_pos(m):                                       # 回调函数
    # print(m.get("symbol"), m.get("long_floating_pnl",0), m.get("short_floating_pnl",0))  # 打印合约、多头浮盈、空头浮盈
@app.on_poslist()                                  # 注册全部持仓回调（当前注释）
def on_poslist(m):                                 # 回调函数
    print(m)                                       # 打印全部持仓
@app.on_account()                                  # 注册账户资金回调
def on_account(m):                                 # 回调函数
    print(m)                                       # 打印账户信息
    print("[account] position_pnl =", m.get("position_pnl"))  # 打印持仓盈亏
app.run()