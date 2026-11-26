# Báo cáo Benchmark & Observability — Day 14

> Kết quả dưới đây được lấy từ các lần chạy local trong Docker/WSL ngày 26/11/2026. Lần Locust đầu tiên trả 502 do image thiếu Uvicorn đã bị loại khỏi benchmark; các bảng tải dùng các lần chạy sau khi sửa Dockerfile.

**Họ tên:** Phạm Lê Chuẩn  
**Mã sinh viên:** 2A202603784  
**Lớp:** L3B  
**Ngày chạy:** 26/11/2026  
**Môi trường:** Windows 11 + WSL2 + Docker Desktop; Docker Engine cấp 8 CPU và 7.67 GiB RAM.

---

## 1. SLO của agent

| SLI | SLO | Lý do chọn ngưỡng này |
|---|---:|---|
| p95 latency `/ask` | ≤ 500 ms | Ngưỡng lab; p95 đại diện cho phần lớn request và hữu ích hơn average để theo dõi trải nghiệm người dùng. |
| Error rate `/ask` | ≤ 2% | Ngưỡng lab cho tỷ lệ request lỗi cho phép. |
| Accuracy trên golden dataset | ≥ 80% | Ngưỡng quality gate của script eval. |

---

## 2. Benchmark hiệu năng (develop, `load_test.py`)

### 2.1 Concurrency và latency — agent v2

Mỗi cấu hình gửi 300 request tới v2 với `MOCK_SLOW_RATE=0.03`, `MOCK_ERROR_RATE=0`.

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
|---:|---:|---:|---:|---:|---:|---|
| 1 | 3.86 | 198.5 | 238.7 | 1708.0 | 0% | PASS |
| 10 | 38.59 | 210.8 | 268.7 | 1728.0 | 0% | PASS |
| 50 | 37.01 | 577.0 | 4102.6 | 5403.1 | 0% | FAIL — p95 |
| 100 | 37.17 | 1471.6 | 5869.9 | 6959.8 | 0% | FAIL — p95 |

**Nhận xét:** RPS tăng mạnh từ concurrency 1 lên 10, rồi gần như bão hòa quanh 37–39 RPS ở concurrency 50–100. Tải cao làm hàng đợi và latency tăng: p95 vượt SLO từ concurrency 50. p99 ở mức thấp cũng cao do mock có 3% request chậm có chủ đích.

### 2.2 Tail latency

Mỗi mức chạy 1.000 request, concurrency 20; chỉ thay đổi `MOCK_SLOW_RATE`.

| `MOCK_SLOW_RATE` | Average (ms) | p95 (ms) | p99 (ms) |
|---:|---:|---:|---:|
| 0 | 228.1 | 308.6 | 505.6 |
| 0.03 | 277.1 | 381.3 | 1737.9 |
| 0.1 | 354.2 | 1703.9 | 1738.2 |

**Nhận xét:** p99 nhảy lên khoảng 1.74 giây khi có 3% request chậm; khi slow rate lên 10%, p95 cũng vượt 1.7 giây. Average tăng ít hơn nhiều so với các percentile đuôi nên không thể dùng average một mình làm SLO.

---

## 3. Benchmark chất lượng (develop, `eval/run_eval.py`)

| Chỉ số | Agent v1 | Agent v2 ban đầu | Agent v2 sau khi sửa KB |
|---|---:|---:|---:|
| Accuracy | 4.35% (1/23) | 91.30% (21/23) | 100% (23/23) |
| Average tokens / câu | 56.2 | 109.1 | 114.5 |
| Tổng cost (USD) | 0.000391 | 0.000762 | 0.000798 |
| Cost / câu đúng (USD) | 0.00039135 | 0.00003627 | 0.00003469 |
| Quality gate | FAIL | PASS | PASS, không regression |

**Các câu v2 trả lời sai ban đầu và cách sửa:**

| ID | Keyword bị thiếu | Thay đổi knowledge base |
|---|---|---|
| `security-02` | `token`, `hết hạn`, `chữ ký` | Thêm mục đối chiếu JWT và API key, nêu token, chữ ký và thời hạn hết hạn. |
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Thêm mục Kubernetes HPA, nêu CPU, memory và custom metrics. |

**Trade-off:** v2 tăng độ chính xác từ 4.35% lên 91.30% trước khi sửa KB và lên 100% sau khi sửa. Số token và tổng cost cao hơn v1 vì v2 thêm bước retrieval/context; tuy vậy cost trên mỗi câu đúng giảm từ khoảng $0.000391 xuống $0.00003469 sau khi sửa KB.

---

## 4. Observability stack (production)

### 4.1 Ảnh minh chứng

Các ảnh đã được đưa vào thư mục `screenshots/` ở gốc repo.

- [x] [Grafana dashboard](screenshots/grafana-dashboard.png) — có traffic, error rate, p95, in-flight, instance và cost.
- [ ] [Jaeger slow trace](screenshots/jaeger-slow-trace.png) — ảnh hiện tại là danh sách trace; cần chụp lại sau khi mở trace để thấy chi tiết span và thời gian.
- [x] [Jaeger error trace](screenshots/jaeger-error-trace.png) — trang chi tiết trace có span `/ask` trả 503 và event `exception` với thông báo upstream mock 503.
- [x] [Prometheus alert firing](screenshots/prometheus-alert-firing.png) — `LLMCostBurnRateHigh` ở trạng thái **FIRING**.

### 4.2 Thí nghiệm “phá hệ thống”

Thời gian firing ước tính từ lúc điều kiện bắt đầu thỏa mãn cộng với thời gian `for` trong alert rule; Prometheus xác nhận trạng thái firing qua API.

| # | Thay đổi | Alert đã firing | Thời gian đến firing | Panel phản ánh rõ nhất |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2` | `AgentHighErrorRate`; error rate đo được khoảng 19.93% | Khoảng 64 giây từ lúc bắt đầu tải; rule `for: 1m` | Error rate / request status |
| B | `MOCK_SLOW_RATE=0.3` | `AgentHighLatencyP95`; p95 khoảng 1.92 giây | Khoảng 130 giây; rule `for: 2m` | Latency p95 |
| C | `LLM_MODEL=mock-llm-large` | `LLMCostBurnRateHigh`; ghi nhận khoảng $20.22/giờ khi firing | Khoảng 133 giây; rule `for: 2m` | Cost burn rate |
| D | Pause một agent instance | `AgentInstanceDown` | Khoảng 35 giây sau khi scrape thất bại; rule `for: 30s` | Instances up |
| E | `AGENT_VERSION=v1` | Không có alert hạ tầng dự kiến; không đo riêng thời gian firing | Không áp dụng | Version / retrieval hit ratio và eval quality gate |

**Phát hiện sự cố ở thí nghiệm E:** Hạ tầng có thể vẫn khỏe trong khi câu trả lời giảm chất lượng. Chạy eval trên golden dataset ở CI/CD, so sánh với baseline, rồi chặn release khi accuracy thấp hoặc có regression. Eval v1 trong lần chạy này chỉ đạt 1/23.

### 4.3 Debug bằng trace

Trace chậm được lấy từ log JSON của lần chạy slow-rate; dùng ID này trong ô **Lookup by Trace ID** của Jaeger để mở chi tiết span.

- `trace_id`: `6b4dab46d0b49938771e29779b68ddbb`
- Tổng thời gian request: **1997.5 ms**
- Span/call chậm nhất: `chat mock-llm-small`, **1695.8 ms**, khoảng **84.9%** tổng thời gian request.
- Trace lỗi được log trong lần error injection: `4dcbe51d5d4d1f200b9ba0e5c66c4589` (`Upstream LLM error: 503 Service Unavailable (mock)`).

Log tương ứng của trace chậm:

```json
{"ts":"2026-11-26T13:33:08.095526+00:00","level":"INFO","service":"observable-agent","instance":"f5453d1ef10c","event":"llm_call","trace_id":"6b4dab46d0b49938771e29779b68ddbb","span_id":"0846ec46982f4879","request_id":"1e7c4401e69d","model":"mock-llm-small","agent_version":"v2","input_tokens":81,"output_tokens":46,"cost_usd":0.00004,"llm_ms":1695.8}
{"ts":"2026-11-26T13:33:08.096575+00:00","level":"INFO","service":"observable-agent","instance":"f5453d1ef10c","event":"http_request","trace_id":"6b4dab46d0b49938771e29779b68ddbb","span_id":"0846ec46982f4879","request_id":"1e7c4401e69d","method":"POST","route":"/ask","status":200,"ms":1997.5}
```

### Ghi chú về lần lỗi 502 trước khi sửa

Ban đầu agent containers crash vì Uvicorn không được tìm thấy trong image. Dockerfile đã được sửa để user runtime dùng `/home/agent` làm home; sau khi rebuild, cả agent khỏe, `/health` và `/ask` trả 200, Prometheus scrape target agent ở trạng thái UP. Lần Locust trả 100% 502 trước đó không được tính là benchmark.

---

## 5. Benchmark scaling (production, Locust headless, 100 users, 2 phút)

Bảng dưới dùng số liệu endpoint `POST /ask` từ CSV Locust; failures là số request lỗi trên tổng request.

| Số instance | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---:|---:|---:|---:|---:|---:|
| 1 | 46.30 | 420 | 2000 | 3100 | 61/5535 (1.10%) |
| 3 | 58.10 | 210 | 720 | 1700 | 70/6934 (1.01%) |

**Giải thích:** Tăng từ 1 lên 3 instance tăng throughput khoảng 25.5%, giảm p50 50% và giảm p95 khoảng 64%. p95 vẫn cao hơn SLO 500 ms; p99 vẫn chịu ảnh hưởng của 3% request mock chậm nên scale ngang không loại bỏ được tail latency. Các lỗi 503 còn lại đến từ mock upstream với error rate mặc định khoảng 1%.

---

## 6. Kết luận

1. Cần theo dõi p95/p99 bên cạnh average; tail latency có thể ảnh hưởng người dùng dù average nhìn ổn.
2. Tăng concurrency không bảo đảm throughput tăng tuyến tính; ở 50–100 concurrent, RPS đã bão hòa trong lần đo này.
3. Metrics giúp nhận ra xu hướng và alert; trace tìm span chậm/lỗi; log có `trace_id` nối sự kiện với trace để debug.

Nếu đưa agent thật lên production, mình sẽ bổ sung SLO burn-rate nhiều cửa sổ, lỗi ở gateway, thời gian chờ Redis, queue depth và eval chất lượng định kỳ.

---

## Tệp bằng chứng

- `reports/load_v2_c1.json`, `load_v2_c10.json`, `load_v2_c50.json`, `load_v2_c100.json`
- `reports/load_v2_slow_0.json`, `load_v2_slow_0.03.json`, `load_v2_slow_0.1.json`
- `reports/eval_v1.json`, `eval_v2.json`, `eval_v2_fixed.json`
- `benchmark-results/scale_1_stats.csv`, `scale_3_stats.csv`
- Các CSV phụ (failures/history) được lưu cùng thư mục `benchmark-results/`.
