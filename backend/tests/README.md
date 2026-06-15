# 测试用例矩阵

| 用例 ID | 测试函数 | 被测端点 | 关键断言 |
|---------|----------|---------|---------|
| T-I-01 | `test_post_hidden_no_batch_no_returns_422` | POST /api/items | status=422；detail 含"批次号" |
| T-I-02 | `test_post_regular_with_batch_no_returns_201` | POST /api/items | status=201；batch_no 允许为 AB202601-01（常规款） |
| T-I-03 | `test_put_only_rarity_hidden_no_batch_no_current_code_passes` | PUT /api/items/{id} | 仅传 `{"rarity":"隐藏"}` 且原无 batch_no → 当前代码拒绝 (422) |
| T-I-04 | `test_put_only_batch_no_null_on_hidden_item_passes_current_code` | PUT /api/items/{id} | 仅传 `{"batch_no":null}` 给隐藏款 → 当前代码放行 (200)（已知漏洞锚点） |
| T-I-05 | `test_create_then_delete_then_list_not_contains` | DELETE + GET /api/items | 软删后列表不含该藏品 |
| T-I-06 | `test_get_deleted_item_returns_404` | GET /api/items/{id} | 软删后单条查询 404 |
| T-I-07 | `test_keyword_hits_style_id` | GET /api/items?keyword=TM-001 | 关键词检索命中 style_id（自拟边界） |
| T-I-08 | `test_page_size_large_does_not_crash` | GET /api/items?page_size=99999 | 分页极值不报错（自拟边界） |
| T-E-01 | `test_post_exchange_item_id_not_found_returns_400` | POST /api/exchanges | item_id 不存在 → 400 含"关联藏品不存在" |
| T-E-02 | `test_post_exchange_item_id_soft_deleted_returns_400` | POST /api/exchanges | item_id 已软删 → 400 含"关联藏品不存在" |
| T-E-03 | `test_soft_delete_item_then_exchange_list_still_shows` | DELETE /items + GET /exchanges | 软删藏品后，置换记录仍在且 item_series/item_name 仍可读 |
| T-E-04 | `test_counterparty_filter_hits` | GET /api/exchanges?counterparty=Alice | 对手方筛选正确（自拟边界） |
| T-E-05 | `test_exchange_invalid_date_format_422` | POST /api/exchanges | 日期格式错误 → 422（自拟边界） |
| T-U-01 | `test_upload_txt_disguised_as_image_returns_400` | POST /api/uploads | .txt 伪装图片 → 400 |
| T-U-02 | `test_upload_png_allowed_returns_200` | POST /api/uploads | .png → 200 |
| T-U-03 | `test_upload_no_extension_returns_400` | POST /api/uploads | 无扩展名文件 → 400（自拟边界） |
| T-U-04 | `test_upload_jpg_case_insensitive_ext` | POST /api/uploads | 大写扩展名 .JPG → 200（自拟边界） |
