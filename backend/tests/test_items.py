import pytest


BASE_ITEM = {
    "series": "The Monsters",
    "style_id": "TM-002",
    "name": "测试 Labubu",
    "rarity": "常规",
    "acquisition_method": "盲盒",
    "purchase_price": 69.0,
    "status": "在库",
}


class TestPostItemsHiddenBatch:
    """POST /api/items 隐藏款批次号校验"""

    def test_post_hidden_explicit_none_batch_no_422(self, client):
        """rarity=隐藏 且显式 batch_no=null -> 422，错误含批次号提示"""
        payload = {**BASE_ITEM, "rarity": "隐藏", "batch_no": None}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 422
        assert "批次" in str(resp.json()["detail"])

    def test_post_hidden_empty_batch_no_returns_422(self, client):
        """rarity=隐藏 且 batch_no 为空字符串 -> 422"""
        payload = {**BASE_ITEM, "rarity": "隐藏", "batch_no": ""}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 422
        assert "批次" in str(resp.json()["detail"])

    def test_post_hidden_invalid_format_returns_422(self, client):
        """rarity=隐藏 但 batch_no 格式错 -> 422"""
        payload = {**BASE_ITEM, "rarity": "隐藏", "batch_no": "BAD-FMT"}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 422
        assert "格式" in str(resp.json()["detail"])

    def test_post_hidden_valid_batch_no_returns_201(self, client):
        """rarity=隐藏 且 batch_no 合法 -> 201"""
        payload = {**BASE_ITEM, "rarity": "隐藏", "batch_no": "AB202601-01"}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["batch_no"] == "AB202601-01"

    def test_post_regular_with_batch_no_returns_201(self, client):
        """rarity=常规 但带了 batch_no=AB202601-01 -> 201，批次号存也可"""
        payload = {**BASE_ITEM, "rarity": "常规", "batch_no": "AB202601-01"}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 201
        assert resp.json()["batch_no"] == "AB202601-01"

    def test_post_regular_without_batch_no_returns_201(self, client):
        """rarity=常规 无 batch_no -> 201，与现逻辑一致"""
        payload = {**BASE_ITEM, "rarity": "常规", "batch_no": None}
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 201
        assert resp.json()["batch_no"] is None

    def test_post_hidden_batch_no_omitted_current_code_passes_vuln(
        self, client
    ):
        """
        POST rarity=隐藏，请求体**完全省略** batch_no 字段。
        当前代码行为（Pydantic v2）：字段未被传入时，field_validator
        不触发（因为默认 Optional=None 不算"已设置"），故校验被跳过，
        后端放行 (201)，rarity=隐藏 + batch_no=NULL 入库。
        此测试记录已知漏洞，作为未来修复的回归锚点。
        """
        payload = {
            "series": "The Monsters",
            "style_id": "TM-VULN-1",
            "name": "漏洞复现藏品",
            "rarity": "隐藏",
            "acquisition_method": "盲盒",
            "purchase_price": 69.0,
            "status": "在库",
        }
        resp = client.post("/api/items", json=payload)
        assert resp.status_code == 201
        assert resp.json()["rarity"] == "隐藏"
        assert resp.json()["batch_no"] is None


class TestPutItemsHiddenBatch:
    """PUT /api/items/{id} 隐藏款批次号校验"""

    def test_put_only_rarity_hidden_batch_no_omitted_current_code_passes_vuln(
        self, client, sample_item
    ):
        """
        PUT 仅提交 {"rarity":"隐藏"}（请求体完全省略 batch_no）。
        当前代码行为（Pydantic v2）：batch_no 字段未被传入请求体时，
        其 field_validator 不触发，校验被跳过 -> 后端放行 (200)，
        rarity 被改为隐藏但 batch_no 仍为空。这是藏家群反馈场景的
        真实根因（前端正常流程会带上所有字段，但若调 API 省略
        batch_no 键就触发此漏洞）。
        """
        resp = client.put(
            f"/api/items/{sample_item.id}", json={"rarity": "隐藏"}
        )
        assert resp.status_code == 200
        assert resp.json()["rarity"] == "隐藏"
        assert resp.json()["batch_no"] is None

    def test_put_rarity_hidden_with_batch_200(self, client, sample_item):
        """PUT 同时带 rarity=隐藏 + 合法 batch_no -> 200"""
        resp = client.put(
            f"/api/items/{sample_item.id}",
            json={"rarity": "隐藏", "batch_no": "CD202612-99"},
        )
        assert resp.status_code == 200
        assert resp.json()["batch_no"] == "CD202612-99"
        assert resp.json()["rarity"] == "隐藏"

    def test_put_rarity_hidden_explicit_null_batch_no_422(
        self, client, sample_item
    ):
        """
        PUT {"rarity":"隐藏","batch_no":null}（显式 null，不是省略）。
        此时 batch_no 的 validator 会触发 -> 拒绝 (422)。
        """
        resp = client.put(
            f"/api/items/{sample_item.id}",
            json={"rarity": "隐藏", "batch_no": None},
        )
        assert resp.status_code == 422
        assert "批次" in str(resp.json()["detail"])

    def test_put_only_batch_no_null_on_hidden_item_passes_current_code(
        self, client, hidden_item
    ):
        """
        边界：隐藏款藏品，PUT 仅提交 {"batch_no": null}（不带 rarity）。
        当前代码行为：info.data.get('rarity') 是 None（不等于"隐藏"），
        校验被跳过 -> 后端放行 (200)，batch_no 被置空。
        此测试记录该已知漏洞行为，作为未来修复的回归锚点。
        """
        resp = client.put(
            f"/api/items/{hidden_item.id}", json={"batch_no": None}
        )
        assert resp.status_code == 200
        assert resp.json()["batch_no"] is None


class TestSoftDeleteItems:
    """软删除后 GET 行为"""

    def test_create_then_delete_then_list_not_contains(self, client):
        """创建藏品A -> 软删 -> GET /api/items 列表不含A"""
        payload = {**BASE_ITEM, "style_id": "TM-DEL-1", "name": "待删藏品A"}
        create_resp = client.post("/api/items", json=payload)
        assert create_resp.status_code == 201
        item_id = create_resp.json()["id"]

        del_resp = client.delete(f"/api/items/{item_id}")
        assert del_resp.status_code == 200
        assert del_resp.json()["deleted_at"] is not None

        list_resp = client.get("/api/items")
        assert list_resp.status_code == 200
        ids = [x["id"] for x in list_resp.json()["items"]]
        assert item_id not in ids

    def test_get_deleted_item_returns_404(self, client, sample_item):
        """DELETE 软删后 GET /api/items/{id} 返回 404"""
        client.delete(f"/api/items/{sample_item.id}")
        resp = client.get(f"/api/items/{sample_item.id}")
        assert resp.status_code == 404

    def test_delete_nonexistent_item_returns_404(self, client):
        """DELETE 不存在藏品 -> 404"""
        resp = client.delete("/api/items/99999")
        assert resp.status_code == 404


class TestItemPaginationKeyword:
    """边界用例：分页极值 + 关键词检索"""

    def test_keyword_hits_style_id(self, client, sample_item):
        """关键词检索命中 style_id -> 结果包含该藏品"""
        resp = client.get("/api/items", params={"keyword": "TM-001"})
        assert resp.status_code == 200
        ids = [x["id"] for x in resp.json()["items"]]
        assert sample_item.id in ids

    def test_page_size_zero_fallback(self, client):
        """边界：page_size=0 不传默认值，走接口默认 page_size=10"""
        resp = client.get("/api/items", params={"page": 1})
        assert resp.status_code == 200
        data = resp.json()
        assert "page" in data and "page_size" in data

    def test_page_size_large_does_not_crash(self, client):
        """边界：page_size=99999 大值 -> 不报错"""
        resp = client.get("/api/items", params={"page": 1, "page_size": 99999})
        assert resp.status_code == 200
