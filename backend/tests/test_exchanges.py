import pytest


BASE_EXCHANGE = {
    "exchange_date": "2026-06-01",
    "counterparty": "藏友张三",
    "price_difference": 50.0,
    "notes": "测试置换",
}


class TestExchangeItemIdValidation:
    """POST /api/exchanges item_id 校验"""

    def test_post_exchange_item_id_not_found_returns_400(self, client):
        """item_id 指向不存在藏品 -> 400，detail 含关联藏品不存在语义"""
        payload = {**BASE_EXCHANGE, "item_id": 99999}
        resp = client.post("/api/exchanges", json=payload)
        assert resp.status_code == 400
        detail = resp.json()["detail"]
        assert "关联" in detail and "不存在" in detail

    def test_post_exchange_item_id_soft_deleted_returns_400(
        self, client, sample_item
    ):
        """item_id 指向已软删藏品 -> 400，关联藏品不存在语义"""
        client.delete(f"/api/items/{sample_item.id}")
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id}
        resp = client.post("/api/exchanges", json=payload)
        assert resp.status_code == 400
        detail = resp.json()["detail"]
        assert "关联" in detail and "不存在" in detail

    def test_post_exchange_valid_item_returns_201(self, client, sample_item):
        """合法 item_id -> 201，item_series/item_name 回填"""
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id}
        resp = client.post("/api/exchanges", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["item_series"] == sample_item.series
        assert data["item_name"] == sample_item.name

    def test_put_exchange_change_to_deleted_item_400(
        self, client, sample_item, db_session
    ):
        """PUT 把 item_id 改为已软删藏品 -> 400"""
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id}
        ex_resp = client.post("/api/exchanges", json=payload)
        ex_id = ex_resp.json()["id"]

        import models
        item_b = models.Item(
            series="B系列", style_id="B-001", name="藏品B",
            rarity="常规", acquisition_method="盲盒",
            purchase_price=69.0, status="在库",
        )
        db_session.add(item_b)
        db_session.commit()
        db_session.refresh(item_b)
        client.delete(f"/api/items/{item_b.id}")

        resp = client.put(
            f"/api/exchanges/{ex_id}", json={"item_id": item_b.id}
        )
        assert resp.status_code == 400
        assert "关联" in resp.json()["detail"]


class TestSoftDeleteItemInExchangeList:
    """软删藏品后，置换记录列表中 item_series/item_name 行为"""

    def test_soft_delete_item_then_exchange_list_still_shows(
        self, client, sample_item
    ):
        """
        藏品B存在 -> POST置换关联B -> 软删B -> GET /api/exchanges
        置换记录仍在；item_series/item_name 仍能读出（SQLAlchemy relationship
        默认不过滤 deleted_at）。
        """
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id}
        create_resp = client.post("/api/exchanges", json=payload)
        assert create_resp.status_code == 201
        ex_id = create_resp.json()["id"]

        client.delete(f"/api/items/{sample_item.id}")
        list_resp = client.get("/api/exchanges")
        assert list_resp.status_code == 200
        data = list_resp.json()
        assert data["total"] >= 1
        found = [x for x in data["exchanges"] if x["id"] == ex_id]
        assert len(found) == 1
        assert found[0]["item_series"] == sample_item.series
        assert found[0]["item_name"] == sample_item.name

    def test_soft_delete_exchange_not_in_list(self, client, sample_item):
        """软删置换记录后 GET /api/exchanges 列表不含该记录"""
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id}
        ex_resp = client.post("/api/exchanges", json=payload)
        ex_id = ex_resp.json()["id"]

        client.delete(f"/api/exchanges/{ex_id}")
        list_resp = client.get("/api/exchanges")
        ids = [x["id"] for x in list_resp.json()["exchanges"]]
        assert ex_id not in ids

    def test_get_deleted_exchange_returns_404(self, client, sample_item):
        """软删置换记录后单条 GET 返回 404"""
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id}
        ex_resp = client.post("/api/exchanges", json=payload)
        ex_id = ex_resp.json()["id"]

        client.delete(f"/api/exchanges/{ex_id}")
        resp = client.get(f"/api/exchanges/{ex_id}")
        assert resp.status_code == 404


class TestExchangePaginationCounterparty:
    """边界用例：对手方检索 + 分页"""

    def test_counterparty_filter_hits(self, client, sample_item):
        """counterparty 筛选 -> 结果正确"""
        p1 = {**BASE_EXCHANGE, "item_id": sample_item.id,
              "counterparty": "Alice"}
        p2 = {**BASE_EXCHANGE, "item_id": sample_item.id,
              "counterparty": "Bob"}
        client.post("/api/exchanges", json=p1)
        client.post("/api/exchanges", json=p2)

        resp = client.get("/api/exchanges",
                          params={"counterparty": "Alice"})
        assert resp.status_code == 200
        names = [x["counterparty"] for x in resp.json()["exchanges"]]
        assert all(n == "Alice" for n in names)
        assert "Bob" not in names

    def test_exchange_invalid_date_format_422(self, client, sample_item):
        """边界：日期格式非 YYYY-MM-DD -> 422"""
        payload = {**BASE_EXCHANGE, "item_id": sample_item.id,
                   "exchange_date": "2026/06/01"}
        resp = client.post("/api/exchanges", json=payload)
        assert resp.status_code == 422
        assert "格式" in str(resp.json()["detail"])
