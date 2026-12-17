# 账号地区：数据在哪台地区服务器上

来源：Mi Fitness 3.59.1 APK（`login/region/RegionManagerImpl`、`RegionViewModel`、`login/request/RegionRequest`、`account/api/bean/UserRegion`）的反编译，以及 2026-12-17 用一个中国区账号做的只读请求。

## app 怎么定地区

- 用户在登录页选国家，默认选中按 IP 查到的国家（`user_region_by_ip`）。
- 国家按 `servers.json` 的表换成地区，存在本地；之后所有请求按这个地区选服务器。
- 进入主页后 app 调 `setUserRegion`，把账号登记到该地区的服务器。
- `getUserRegion` 在 APK 里有定义，没有找到调用处。

所以一个账号可以在多个地区登记过。

## `GET healthapp/region/user_region`

签名路径是 `/region/user_region`（用完整路径签名会得到 401），不带 `data` 参数。每个地区的服务器各答各的，同一个会话在六台服务器上都有效：

| 服务器上的状态 | `result` |
|---|---|
| 账号在这里登记过 | `{"country": ..., "region": <本服务器的地区>}` |
| 没有登记过 | `{"advise_country": ..., "advise_region": ...}` |

建议值是按账号还是按 IP 给的，没有验证：测试用的账号和网络都在中国。mifit 不使用建议值。

在没有数据的地区服务器上读数据，返回成功和 0 行，没有错误。

## mifit 的做法

`mifit.auth.account_region`：逐台询问；只有一个登记地区就用它；有多个，或有服务器没有回答时，取最近 92 天里每日步数最新的地区；仍分不清就报 `RegionError`，由用户用 `--country` 指定。

没有验证的：非中国区账号的实际应答和数据读取。
