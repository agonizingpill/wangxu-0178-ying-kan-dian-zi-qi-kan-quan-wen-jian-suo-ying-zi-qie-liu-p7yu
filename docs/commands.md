# 影刊 · 电子期刊全文检索影子切流接口字段

`POST /login` 接收 role 和 password，取返回的 token 写入 `Authorization: Bearer <token>`。默认会话一小时。`GET /catalog` 列出请求字段。输入不接受多余字段。`list` 是非空字符串的数组，可为空数组。`dict` 是 JSON 对象。时间值由上游提供，示例按同一业务时间基准重放。

`POST /actions/<命令>` 支持可选的 `Idempotency-Key` 与十进制版本头 `If-Match`。同一角色的请求号不可更换内容，重试返回首次提交的回执。读取最新值请查 `GET /records/<表名>?id=<主键>`。省略 id 返回分页结果，支持 limit、after 偏移和 URL 编码的 where 等值过滤 JSON。`GET /history/<表名>?id=<主键>&after=0` 返回版本序列。`GET /changes?after=0` 返回字段差异，后续传入 cursor。viewer 可查当前记录、历史和变更。

### 栏目语料

`POST /actions/index_text`

请求字段为 doi (str)，channel (str)，title (str)，full_text (str)，withdrawn (bool)。首字段 `doi` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注原始字段。

常见拒绝代码包括 `invalid_doi`、`move_channel`、`cannot_restore`、`short_text`。

```json
{
  "doi": "10/a",
  "channel": "纤维",
  "title": "纤维检测",
  "full_text": "棉纱拉伸 棉纱强度 棉纱湿度",
  "withdrawn": false
}
```

### 检索路由

`POST /actions/activate`

请求字段为 channel (str)，minimum (int)，margin (float)，boost (int)。首字段 `channel` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注engine。

常见拒绝代码包括 `unsafe_guard`、`bad_boost`、`empty_channel`、`active_trial`。

```json
{
  "channel": "纤维",
  "minimum": 2,
  "margin": 0.3,
  "boost": 4
}
```

### 同请求双路检索

`POST /actions/search`

请求字段为 request_id (str)，channel (str)，query (str)，depth (int)。首字段 `request_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注baseline、enhanced、served、corpus、generation。

常见拒绝代码包括 `invalid_request`、`empty_channel`、`bad_query`。

```json
{
  "request_id": "u",
  "channel": "纤维",
  "query": "棉纱",
  "depth": 1
}
```

### 编辑命中反馈

`POST /actions/judge`

请求字段为 request_id (str)，target (str)。首字段 `request_id` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注lift。

常见拒绝代码包括 `wrong_article`、`duplicate_vote`、`corpus_changed`、`route_changed`。

```json
{
  "request_id": "u",
  "target": "10/a"
}
```

### 劣化自动回退

`POST /actions/inspect`

请求字段为 inspection (str)，channel (str)。首字段 `inspection` 是记录标识。响应保留经业务处理的字段，返回版本号 `rev`，结果关注pairs、delta、reverted。

常见拒绝代码包括 `no_challenger`、`sealed_window`。

```json
{
  "inspection": "r",
  "channel": "纤维"
}
```

## 关联写入

`GET /effects/<表名>?id=<主键>&rev=<版本>` 查询同一命令写入的全部行。`before` 为 0 时代表新记录，`superseded` 表示查询时该版本已被后续业务覆盖。
