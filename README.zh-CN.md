# mifit

[![CI](https://github.com/Jenwein/mifit/actions/workflows/ci.yml/badge.svg)](https://github.com/Jenwein/mifit/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/mifit)](https://pypi.org/project/mifit/)

[English](README.md) · **简体中文**

mifit 可以从小米云端读取你自己的「小米运动健康」（Mi Fitness）数据。你可以用命令行把数据导出为 JSON，在 Python 里分析，或通过 MCP 让 AI 助手帮你查看。

小米运动健康 App 会把步数、心率、睡眠等数据同步到云端，但小米没有向个人开放查询这些数据的公开 API。mifit 通过扫码登录你的账号，读取 App 已同步的数据。

> **非官方项目。** 本项目独立于小米，未经小米背书，也未获得小米支持。详见[免责声明](#免责声明)。

欢迎分享实测结果。无论是某款设备、某个账号地区能正常使用，还是在哪一步遇到了问题，都可以[开一个 Issue](https://github.com/Jenwein/mifit/issues/new/choose)。也欢迎直接贡献文档和代码，参与方式见[开发与贡献](#开发与贡献)。

## 能读取哪些数据

| 数据类型 | 能读到什么 | `records` 类型 | 与 App 核对情况 |
|---|---|---|---|
| `steps` | 每日步数、距离 | `StepRecord` | 已核对 |
| `heart_rate` | 逐次心率采样 | `HeartRatePoint` | 已核对 |
| `heart_rate_daily` | 每日平均、最高、最低和静息心率 | `HeartRateDailySummary` | 已核对 |
| `consumption` | 每日静息消耗、活动消耗、摄入和总消耗热量 | `ConsumptionRecord` | 已核对 |
| `sleep` | 每日睡眠总量、各阶段分钟数、各次睡眠及其阶段时间线 | `SleepRecord` → `SleepSession` → `SleepStage` | 已核对；睡眠分数未能核实，仅保留在 `raw` 中 |
| `workouts` | 每次运动的起止时间、类型、时长、距离、活动及总消耗热量、平均及最高心率、步数 | `Workout` | 已核对 |
| `workout_detail` | 户外跑步和骑行的逐秒采样（心率、累计距离和步数、步频或踏频、配速或速度）及 GPS 轨迹 | `WorkoutDetail` → `WorkoutSample` / `TrackPoint` | 各核对过一次跑步和骑行；跑步海拔与 App 相差几米，海拔仅保留在 `raw` 中 |
| `spo2_daily` | 每日平均、最高、最低血氧饱和度（SpO₂） | `Spo2DailySummary` | 已核对 |
| `spo2` | 逐次血氧读数 | `Spo2Point` | 已核对 |
| `stress_daily` | 每日平均、最高、最低压力值，以及放松、轻度、中度、重度各区间的分钟数 | `StressDailySummary` | 已核对 |
| `activity_daily` | App「活力指标」页的活动次数、活动时长和活动消耗的卡路里 | `ActivityDailySummary` | 已核对 |
| `weight` | 每次称重的时间、体重、BMI | `WeightRecord` | 已核对；身体成分未能核实，仅保留在 `raw` 中 |
| `profile`（独立命令 `mifit profile`） | 身高、体重，以及每日步数、卡路里和活动时长目标 | `UserProfile` | 已核对 |
| `raw`（命令 `mifit raw`，Python 方法 `client.raw`、`raw_window`、`daily_report`） | 查询 fitness-data 或 daily-report 接口中任意键的数据行 | 无；保留服务端字段 | 不适用 |

「已核对」指在一个中国区真实账号（UTC+8）上，将返回值与小米运动健康 App 中显示的数值做过比较。对于尚未单独支持的键，可以用 `mifit raw`（Python 中用 `raw_window`）查看原始数据行，或加 `--daily`（Python 中用 `daily_report`）查看日报。

各版本的更新和不兼容改动见[更新日志](CHANGELOG.md)。

## 安装

需要 Python 3.12 或更高版本。使用 `uv` 时，它可以按需安装 Python。

```bash
uv tool install mifit     # 推荐：独立环境，可直接在终端使用 `mifit`
pipx install mifit        # 通过 pipx 安装到独立环境
pip install mifit         # 安装到当前环境，供 Python 代码调用
```

升级时使用与安装方式对应的命令：`uv tool upgrade mifit`、`pipx upgrade mifit` 或 `pip install -U mifit`。

## 登录

```bash
mifit login
```

终端会显示二维码和登录链接。用手机上的小米或小米运动健康 App 扫码，或打开链接，然后确认登录。整个过程无需向 mifit 提供密码。

登录会话保存在 `~/.mifit/session.json`（Windows 上为 `%USERPROFILE%\.mifit\session.json`）。**请像保管密码一样保管这个文件，切勿分享或提交到版本库。** 会话本身具有超出读取健康数据的权限。文件里还有用于续期的账号级 `passToken`，可用来获取其他小米服务的令牌，因而关系到整个小米账号的安全。即使当前会话令牌已经过期，`passToken` 仍可能长期有效。Linux 和 macOS 上该文件仅当前用户可读，Windows 上依靠用户配置目录的权限保护。

如果小米要求额外的安全验证，`mifit login` 会打印验证链接。打开链接完成验证后，再运行一次 `mifit login`。

小米把各地区的数据放在各自的服务器上。确认登录后，mifit 会询问六个地区服务器，查明账号在哪里登记过，并显示识别到的地区。如果无法确定，登录会中止，并请你用两位国家代码指明在小米运动健康 App 中选择的国家：

```bash
mifit login --country GB
```

如果 App 里有数据而导出结果为空，请检查登录时显示的地区；地区不对时重新登录，并加上 `--country`。

## 在 AI 助手中使用（MCP）

`mifit mcp` 提供一个 [Model Context Protocol (MCP)](https://modelcontextprotocol.io) 服务。Claude Desktop、Claude Code、Cursor 或 VS Code 等客户端可以在你的电脑上启动它。当你问「我上周睡得怎么样？」时，助手就可以调用工具读取相应数据。

**哪些数据会离开电脑？** 助手调用工具得到的结果会随对话发送给助手的模型提供商。默认模式使用标准输入输出（stdio），不监听网络端口。登录信息保存在本机的 `~/.mifit`，工具结果中不包含凭据。服务只读取健康数据，登录工具会把新会话存到本地。GPS 轨迹默认关闭，只有启动时加上 `--allow-gps`（或在 Claude Desktop 扩展里打开 **Allow GPS tracks**），且助手明确请求轨迹时才会返回。轨迹可能暴露住址等位置信息。如果要供其他设备使用，可以启用[远程访问](#远程访问)，该模式会监听网络端口。

**首次登录。** 在终端运行：

```bash
uvx mifit login
```

如果已用 `uv tool install mifit` 安装，直接运行 `mifit login`。手边没有终端时，也可以让助手帮你登录，它会调用 `login_start` 返回二维码，供你用小米或小米运动健康 App 扫描。

**连接助手。** `uvx` 随 [uv](https://docs.astral.sh/uv/) 提供，会按需下载并运行 mifit。Claude Code 可直接运行：

```bash
claude mcp add --scope user mifit -- uvx mifit mcp
```

其他客户端使用各自对应的配置：

```jsonc
// Claude Desktop: %APPDATA%\Claude\claude_desktop_config.json
// (macOS: ~/Library/Application Support/Claude/claude_desktop_config.json)
{"mcpServers": {"mifit": {"command": "uvx", "args": ["mifit", "mcp"]}}}

// Cursor: ~/.cursor/mcp.json
{"mcpServers": {"mifit": {"type": "stdio", "command": "uvx", "args": ["mifit", "mcp"]}}}

// VS Code: .vscode/mcp.json
{"servers": {"mifit": {"command": "uvx", "args": ["mifit", "mcp"]}}}
```

如果已经用 `uv tool install mifit` 安装，也可以把命令写成 `mifit`，参数只填 `mcp`。如果需要 GPS 轨迹，在 `mcp` 后追加 `--allow-gps`，例如使用 `uvx` 时参数为 `["mifit", "mcp", "--allow-gps"]`。

支持从官方 [MCP Registry](https://modelcontextprotocol.io/registry/about) 安装服务的客户端，可以搜索 `io.github.Jenwein/mifit`。

**Claude Desktop 扩展。** Windows 或 macOS 用户可以从[最新发行版](https://github.com/Jenwein/mifit/releases/latest)下载并打开 `mifit-<version>.mcpb`，按 Claude Desktop 的提示安装，也可以在 Settings → Extensions 中安装。**Allow GPS tracks** 开关默认关闭。扩展自带对应版本的 mifit，升级时安装新版的 `.mcpb` 即可。扩展和上面的 JSON 配置任选一种，避免重复配置。

**可用工具。** 日期按本地日历日计算。

| 工具 | 用途 | 单次范围 |
|---|---|---|
| `get_status` | 查看今天的日期、时区、登录状态和 GPS 开关；无需访问云端 | — |
| `get_steps` | 每日步数和距离 | 92 天 |
| `get_calories` | 每日静息消耗、活动消耗、摄入和总消耗热量 | 31 天 |
| `get_activity` | 每日活动次数、时长和消耗热量 | 92 天 |
| `get_heart_rate_daily` | 每日平均、最高、最低和静息心率 | 92 天 |
| `get_sleep` | 每日睡眠和各次睡眠记录，可按需获取阶段时间线 | 92 天，含阶段时为 7 天 |
| `get_spo2_daily` | 每日血氧摘要 | 92 天 |
| `get_stress_daily` | 每日压力水平及各压力区间的分钟数 | 92 天 |
| `get_weight` | 称重记录 | 92 天 |
| `get_workouts` | 运动记录 | 92 天 |
| `get_heart_rate` | 心率采样，超过 500 条时分桶汇总 | 7 天 |
| `get_spo2` | 血氧读数，超过 500 条时分桶汇总 | 7 天 |
| `get_workout_detail` | 户外跑步或骑行的逐秒采样；启用 `--allow-gps` 或扩展里的 **Allow GPS tracks** 后可按需获取轨迹 | 1 次运动，最多 500 行 |
| `get_profile` | 身高、体重和每日目标 | — |
| `login_start` | 开始扫码登录并返回二维码 | — |
| `login_status` | 查看本次扫码登录的进度 | — |

工具返回 Python API 的 `records`，时间显示为带时区的本地时间（如 `2026-10-07T23:12:00+08:00`），不包含 Unix 秒数形式的时间戳或 `raw` 原始数据层。密集采样会缩减到最多 500 行，处理方式会写入 `notes`。结果缓存 5 分钟，期间重复查询同一结果无需再次访问云端。

可以直接问「我这个月的静息心率升高了吗？」，助手会自行选择工具。

### 远程访问

`mifit mcp --transport http` 可以通过 [Streamable HTTP](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports#streamable-http) 常驻运行，让其他设备上的助手也能使用。请在保存登录会话的机器上运行，例如已加入 Tailscale 或 Headscale 私有网络的家用服务器：

```bash
uv tool install mifit
mifit login    # 在服务器上登录一次，会话保存在服务器的 ~/.mifit
mifit mcp --transport http --host 100.64.0.5 --port 8766 --allowed-host mifit.ts.internal:8766
```

- `--host ADDRESS` 指定监听地址，默认的 `127.0.0.1` 仅允许本机访问。填入服务器的私网地址即可供该网络访问；`0.0.0.0` 会监听所有网络接口。
- `--port PORT` 指定端口，默认 `8766`。`--path PATH` 指定端点路径，默认 `/mcp`。
- `--allowed-host HOST[:PORT]` 指定可接受的 HTTP `Host` 请求头。MCP SDK 始终启用 DNS 重绑定防护，未识别的 `Host` 会收到 HTTP 421。监听回环地址或所有接口时，默认接受 `127.0.0.1`、`localhost` 和 `[::1]` 的任意端口。监听其他地址时，默认接受 `--host` 地址及其配置的端口。按客户端实际发送的名称添加，例如 `mifit.ts.internal:8766` 或允许任意端口的 `mifit.ts.internal:*`，多个名称可重复传入此选项。
- `--allow-gps` 的作用与 stdio 模式相同。

日期和本地时间按服务器时区计算。如需使用自己的时区，启动时设置 `TZ=Asia/Shanghai` 等时区值。下方 systemd 示例中的 `Environment=` 行就是为此准备的。

服务启动时会在标准错误中打印 URL 和可接受的 `Host` 值。在运行助手的设备上添加这个 URL：

```bash
claude mcp add --scope user --transport http mifit http://mifit.ts.internal:8766/mcp
codex mcp add mifit --url http://mifit.ts.internal:8766/mcp
```

其他客户端把同一 URL 配置为 Streamable HTTP（`http`）服务即可。服务器没有终端时，可以让助手调用 `login_start`。二维码通过工具结果返回，无需在服务器上打开窗口，会话也会保存在服务器上。如果小米要求安全验证，请在服务器终端（例如通过 SSH）运行 `mifit login` 并按提示操作。

**谁能访问？** HTTP 服务没有身份验证。任何能访问这个端口的人都可以读取你的健康数据，也可以发起新登录并替换当前会话。服务器上的会话文件还可用于访问整个小米账号，详见[登录](#登录)。请仅监听私网地址，不要把端口转发到公网，并用私网访问规则限制可连接的设备。监听回环以外的地址时，服务会在标准错误中输出警告。请求使用明文 HTTP，在 Tailscale 或 Headscale 私网内，设备间的流量由 WireGuard 加密。

要让服务常驻，可创建 systemd 用户服务。此示例使用 `uv tool install` 安装的 `mifit`：

```ini
# ~/.config/systemd/user/mifit.service
[Unit]
Description=mifit MCP server (streamable HTTP)

[Service]
ExecStart=%h/.local/bin/mifit mcp --transport http --host 100.64.0.5 --port 8766 --allowed-host mifit.ts.internal:8766
# 如需使用与服务器不同的时区，可取消下一行的注释。
#Environment=TZ=Asia/Shanghai
# 开机后如果私网地址尚不可用，失败时自动重试。
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user enable --now mifit
loginctl enable-linger "$USER"   # 退出登录后继续运行用户服务
```

## 导出数据

```bash
mifit export <domain> --from YYYY-MM-DD --to YYYY-MM-DD [--json PATH] [--full] [--no-track] [--chunk day|week|month] [--long] [--resume]
```

- `<domain>` 指定数据类型，可选 `activity_daily`、`consumption`、`heart_rate`、`heart_rate_daily`、`sleep`、`spo2`、`spo2_daily`、`steps`、`stress_daily`、`weight`、`workouts` 和 `workout_detail`。其中 `workout_detail` 提供户外跑步和骑行的逐秒采样及 GPS 轨迹。
- `--from` 和 `--to` 指定本地起止日期，包含首尾两天。
- `--json PATH` 把结果写入文件；省略时写到标准输出。
- `--full` 仅用于 `heart_rate`。它从结束日期向前翻页，忽略 `--from`，无论跨度多长都无需 `--long`。它只执行一次读取，不能与 `--chunk`、`--long` 或 `--resume` 一起使用。详见[已知限制](#已知限制)。
- `--no-track` 仅用于 `workout_detail`。跳过 GPS 文件，既不请求也不写入轨迹。
- `--chunk day|week|month` 指定每块的长度，分别为 1、7、31 天。查询范围超过一块时才拆分，默认长度取决于数据类型。
- `--long` 允许导出超过 92 天的数据。
- `--resume` 从 `PATH.partial` 继续中断的导出，需要与 `--json` 一起使用。

例如，将一周的睡眠记录导出为文件：

```bash
mifit export sleep --from 2026-10-01 --to 2026-10-07 --json sleep.json
```

输出是一个包含三个列表的 JSON 对象：

```json
{ "records": [], "raw": [], "notes": [] }
```

### 长时间范围与断点续传

从 `--from` 起算，原始心率、血氧采样和运动详情默认每 7 天一块，其他数据每 31 天一块。范围不超过一块时只读取一次；超过时依次读取各块，同一时间只发一个请求，并将进度写到标准错误。最终合并成同样结构的一份结果。跨多块时，每条 `notes` 都标有来源块。超过 92 天的查询可能需要大量请求，耗时可达数分钟，需显式加上 `--long`。`heart_rate --full` 忽略起始日期，始终只读取一次，无需分块或添加 `--long`。

```bash
mifit export heart_rate --from 2026-01-01 --to 2026-06-30 --long --json heart_rate.json
```

使用 `--json PATH` 时，已完成的块和导出参数（数据类型、日期、块大小）保存在 `PATH.partial`。这个临时文件不含登录凭据，但包含已导出的健康数据，请像保管最终结果一样保管它。网络错误、会话过期或按下 Ctrl+C 导致中断后，在原命令后加上 `--resume` 即可只读取缺失的块。最终输出与一次完成的导出相同，写入成功后会删除临时文件。输出到标准输出时也会分块，但无法续传。

任一块读取失败都会停止导出，不自动重试。如果某一块反复失败，可以分别导出它前后的日期范围。

### 用 `mifit raw` 查询任意键

```bash
mifit raw <key> --from YYYY-MM-DD --to YYYY-MM-DD [--daily [--tag TAG]] [--json PATH] [--long]
```

使用 `mifit raw` 可以读取 fitness-data 接口中任意键的原始数据行。加上 `--daily` 则读取 daily-report 接口。已有专门读取方法的键（如 `heart_rate`）也可以这样查。

- 输出结构为 `{records: [], raw, notes}`。`raw` 保留服务端数据行的字段，并将 `value` 从 JSON 字符串解码。`records` 始终为空。
- 查询原始采样时会提前一天向服务端取数，再保留请求区间内的数据，以补全区间开头几小时的采样。
- 使用 `--daily` 时，每个有数据的本地日历日返回一行。`--tag TAG` 可以选择其他聚合标签，默认为 `daily_report`。
- 整个区间作为一次查询，可在内部翻页。超过 92 天需要 `--long`，不支持 `--resume`。
- 已知的键见[数据键目录](notes/domain-catalog.md)。

```bash
mifit raw stress --from 2026-10-01 --to 2026-10-07 --json stress.json
```

## Python API

```python
from mifit import MiFit

client = MiFit()  # 使用 `mifit login` 保存的会话

steps = client.steps("2026-10-01", "2026-10-07")
for day in steps.records:
    print(day.date, day.steps, day.distance_m)

sleep = client.sleep("2026-10-01", "2026-10-07")
energy = client.consumption("2026-10-01", "2026-10-07")
heart = client.heart_rate("2026-10-07", "2026-10-07")      # 读取一个时间窗口
heart_full = client.heart_rate("2026-10-07", "2026-10-07", full=True)

detail = client.workout_detail("2026-10-12", "2026-10-12")  # 逐秒采样和 GPS 轨迹
no_gps = client.workout_detail("2026-10-12", "2026-10-12", track=False)

rows = client.raw("sleep", "2026-10-07", "2026-10-07")     # 按服务端原样读取任意 fitness-data 键
window = client.raw_window("stress", "2026-10-07", "2026-10-07")        # 补全窗口开头的采样
daily = client.daily_report("valid_stand", "2026-10-01", "2026-10-07")  # 按天读取日报
```

`raw_window(key, ...)` 会提前一天取数，再筛出所选区间内的数据行并解码 `value`，用于获取完整的原始数据窗口。`daily_report(key, ...)` 返回有数据的各天的日报，可用 `tag=` 指定默认 `daily_report` 以外的标签。两者都将数据行放在 `raw` 中，`records=[]`。哪些键可用、哪些含义已核实，见[数据键目录](notes/domain-catalog.md)。

`workout_detail` 的 `records` 中，每次运动对应一个 `WorkoutDetail`。其中 `workout` 是运动摘要（与 `workouts` 返回的 `Workout` 同型），`samples` 是每个有记录的秒对应的 `WorkoutSample`，`track` 是由 `TrackPoint` 组成的轨迹。传入 `track=False` 即可跳过 GPS 文件。

日期可以是 `"YYYY-MM-DD"` 字符串（按本地日历日计算，包含首尾两天），也可以是整数形式的 Unix 时间戳（秒）。各数据类型的读取方法返回包含 `records`、`raw` 和 `notes` 的结果。`raw(key, ...)` 可读取 fitness-data 接口（`data/get_fitness_data_by_time`）任意键的服务端原始数据行。需要完整窗口时使用 `raw_window`，需要日报时使用 `daily_report`。

mifit 自定义异常都派生自 `mifit.MiFitError`：

- `AuthError` 表示没有可用会话，或收到了 HTTP 401。
- `RenewalError` 是 `AuthError` 的子类，表示自动续期后仍无法解决 HTTP 401，需要重新登录。
- `ApiError` 表示服务端拒绝请求或返回了无法解析的响应。
- `NotificationRequiredError` 表示登录时小米要求额外的安全验证。
- `RegionError` 表示登录时无法确定账号所在地区，可向 `login_qr` 传入 `country="GB"` 指明。

网络故障会抛出 `requests` 的异常，日期参数无效会抛出 `ValueError` 或 `TypeError`。

查询较长范围时可以用 `read_chunks` 逐块读取，再用 `merge_chunks` 合并。默认块大小与 CLI 相同，可通过 `size="day"`、`"week"` 或 `"month"` 覆盖。分块读取的日期参数只接受 `"YYYY-MM-DD"` 字符串。

```python
from mifit.chunks import merge_chunks

parts = []
for chunk, part in client.read_chunks("heart_rate", "2026-01-01", "2026-06-30"):
    print(chunk.label, len(part.records))  # 循环迭代到该块时才读取数据
    parts.append((chunk, part))
heart = merge_chunks(parts)  # 合并后的 records 与一次读取整个区间一致
```

要从中断处继续，给 `read_chunks(..., skip=labels)` 传入已取得的块标签。`options=` 可将关键字参数传给每个块的读取方法，例如用 `{"track": False}` 跳过 `workout_detail` 的轨迹。`options={"full": True}` 会引发 `ValueError`，因为从每个块的结束日期向前翻页会重复读取同一批采样。需要这样查询时，请单独调用一次 `heart_rate(..., full=True)`。Python 库没有 92 天上限；查询范围越长，请求越多，请按需选择日期。

遇到 HTTP 401 时，客户端会用 `passToken` 为会话续期一次并重发请求。使用 `mifit login` 保存的会话时，新会话会写回 `~/.mifit`。显式传入会话（`MiFit(session)`）时，只在内存中续期，可通过 `client.session` 取出新会话并自行保存。`MiFit(auto_renew=False)` 关闭自动续期，收到 401 即抛出 `AuthError`。

如需离线使用测试替身，可通过 `MiFit(http=...)` 注入 HTTP 客户端。开启续期时，续期请求也使用这个客户端，其 `get` 方法除 `params=`、`headers=`、`timeout=` 外，还需支持 `cookies=` 和 `allow_redirects=`（`requests.Session` 满足要求）。没有注入客户端时，续期会使用单独创建的 `requests.Session`。

## 如何理解 raw、records 和 notes

- **`raw`** 保留服务端字段名和解码后的数据内容。通常是每行内层的 `value`，热量数据为响应的 `result` 对象，运动详情为每次运动的摘要和文件解码后保留的原始值。一般不会保留服务端数据行的全部外层字段。通用读取方法 `raw_window`、`daily_report` 和命令 `mifit raw` 是例外：它们保留请求区间内的完整数据行，包括外层字段及已解码的 `value`。
- **`records`** 是带类型的数据类（dataclass），使用 `asleep_min`、`avg_hr_bpm` 等字段名。字段含义经过 App 显示值或 App 代码核实后才会放入这一层。作者的设备没有记录 REM 睡眠，因此这一阶段的含义仅依据 App 代码确认。App 只显示睡眠评级，数值分数无法核实，所以 `sleep_score` 只保留在 `raw` 中。服务端未报告的值用 `None` 表示，不会填成 `0`。
- **`notes`** 说明本次结果中需要留意的情况，例如跳过了哪些行，或哪些数据可能不完整。

## 已知限制

- **数据以云端同步为准。** App 关闭云同步或尚未同步时，可能缺少数据或出现延迟，当天的数据尤其可能不完整。
- **卡路里圆环由 App 合成。** App 会合并云端与手机本地的活动数据，因此当天的 `consumption` 可能低于圆环显示值。`steps` 的 `step_calories` 表示步数报告中的步行消耗。
- **原始采样窗口的开头可能缺失。** 已检查的密集采样键 `heart_rate`、`spo2`、`stress`、`calories` 都有同样的情况：服务端会漏掉请求窗口的第一个时间桶。`heart_rate`、`spo2`、`weight`、`raw_window` 和 `mifit raw` 会提前一天取数，再裁剪到所选范围。`raw(key, ...)` 保留服务端原始结果，如需完整窗口请用 `raw_window`。心率专用的 `--full`（`full=True`）从结束日期向前翻页，忽略起始日期，最多读取 10 页。如果还有更早的数据，会在 `notes` 中说明。详见[心率核查](notes/08-heart-rate-keys-and-completeness.md)、[血氧与体重核查](notes/11-spo2-weight-profile.md)和[数据键目录](notes/domain-catalog.md)。
- **JSON 中的非有限数值。** JSON 无法表示 NaN 和 Infinity。CLI 会将它们替换为 `null`，并在 `notes` 中记录替换数量。
- **服务端可能提前结束分页。** 如果服务端表示还有下一页，却没有提供可用游标，读取将在此停止，并在 `notes` 中提示所选范围可能缺少数据行。
- **运动详情仅支持户外跑步和骑行。** 目前支持已见过的运动记录文件版本 8 和 5，以及 GPS 文件版本 2。步行、徒步、游泳、室内跑步等其他类型或其他文件版本只返回说明，没有逐秒采样。支持它们需要真实文件来确认并编写对应的格式定义。海拔仅保留在 `raw`。每次调用最多读取 10 次运动的详情，长时间范围按周分块。GPS 轨迹可能暴露住址等位置，可用 `--no-track`（`track=False`）跳过。输出不含下载链接和密钥。
- **中国区以外的运动文件尚未验证。** 下载仅允许来自 `.fds.api.xiaomi.com` 下的主机，这是中国区账号实际观察到的域名。遇到其他主机的链接时会跳过下载并给出说明，该次运动仍保留摘要，但没有采样或轨迹。
- **只读访问。** mifit 不会写入、修改或删除你账号中的数据。
- **会话会过期。** 收到 HTTP 401 时，mifit 会用保存的 `passToken` 续期一次并重试。续期失败或旧会话中没有 `passToken` 时，请重新运行 `mifit login`。续期已于 2026-10-15 实测；未续期会话的有效期已观察到至少 22 小时，确切时长仍未知。登录、401 和续期事件记录在 `~/.mifit/session-log.jsonl`，只记录事件、时间和已过时长。401 也可能表示请求签名遭拒；续期后立即再收到 401 时会按此处理，不再重试。
- **实测覆盖有限。** 目前只用一个中国区账号做过验证。其他地区已支持识别和路由，但尚未实测读取数据，小米也可能随时更改协议。
- **请求频率有限制。** 请求逐个发送，间隔约一秒，并加入少量随机延迟。长时间范围按块读取，CLI 查询超过 92 天通常要加 `--long`。这些措施能降低触发限流的概率，但无法完全避免。

## 开发与贡献

欢迎直接提交文档改进或小修复的 PR。如果打算添加新功能或做较大改动，建议先开 Issue 讨论。

```bash
git clone https://github.com/Jenwein/mifit.git
cd mifit
pip install -e ".[test]"
python -m pytest -q
```

测试可完全离线运行。测试使用模拟传输层代替小米云端，任何试图建立网络连接的测试都会失败。`test` 依赖组包含 `tzdata`，因此在没有自带时区数据库的 Windows 上也能测试夏令时。CI 会在 Linux 上使用 Python 3.12、3.13 和 3.14 运行测试。

## 免责声明

mifit 是独立的非官方项目，与小米没有隶属关系，也未经小米背书或支持。「小米」和「Mi Fitness」是各自权利人的商标，此处仅用于说明软件的兼容对象。

本项目用于使用**你自己的账号**读取**你自己的数据**。自动访问可能与小米的服务条款冲突，并可能导致账号被限流或限制使用，使用风险由你自行承担。输出内容不构成医疗建议。软件按现状提供，不附带任何形式的担保，详见[许可证](LICENSE)。

## 致谢

请求签名与加密、传输层、地区映射表和 STS 令牌交换改编自 kevinkwee 的 [Mi-Fitness-Sync](https://github.com/kevinkwee/Mi-Fitness-Sync)（MIT 许可证）。详见[第三方版权声明](THIRD_PARTY_NOTICES)。

## 许可证

本项目采用 [MIT 许可证](LICENSE)。
