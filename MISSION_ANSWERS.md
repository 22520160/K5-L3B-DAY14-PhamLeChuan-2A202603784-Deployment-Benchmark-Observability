# Day 14 Lab — Mission Answers

> Student: Phạm Lê Chuẩn  
> Student ID: 2A202603784  
> Class: L3B

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found

Trong `01-localhost-vs-production/develop/app.py`:

1. API key và database URL hard-code trong source (`OPENAI_API_KEY`, `DATABASE_URL`); key thật nếu commit public sẽ bị lộ và cần thu hồi/rotate.
2. Bật `DEBUG = True` cố định; debug mode có thể lộ thông tin nội bộ và không phù hợp production.
3. In câu hỏi, response và cả API key bằng `print()`; log có thể rò rỉ secret/dữ liệu người dùng, đồng thời khó truy vấn máy móc.
4. Không có `/health` nên platform không có liveness probe để phát hiện process hỏng.
5. Bind `localhost:8000`, port cố định và `reload=True`; container/cloud cần bind `0.0.0.0`, đọc `PORT` từ môi trường và tắt reload ở production.
6. Không quản lý shutdown/lifecycle để hoàn tất request đang chạy và đóng kết nối đúng cách.

Nếu secret đã được push lên GitHub, xóa khỏi file là chưa đủ: phải revoke/rotate ngay, đưa secret vào secret manager/env vars, rồi kiểm tra lịch sử Git.

### Exercise 1.2: Vì sao stateless và dev/prod parity quan trọng?

- Stateless nghĩa là request bất kỳ nào cũng có thể được xử lý bởi bất kỳ instance nào; session/state dùng chung được lưu ở Redis/database thay vì RAM riêng của một process. Khi restart hoặc scale ngang, lịch sử không mất và không cần sticky session.
- Dev/prod parity là giữ runtime, cấu hình, dependencies và dịch vụ phụ trợ gần nhau giữa local và production. Việc phát triển bằng Docker Compose với Redis giúp phát hiện sớm lỗi cấu hình/kết nối thay vì chỉ gặp sau deploy.
- Nếu code thay đổi nhưng môi trường khác nhau, “chạy được trên máy tôi” không chứng minh image production chạy được.

### Exercise 1.3: Comparison table

| Feature | Develop | Production | Why important? |
|---|---|---|---|
| Config | Giá trị thử nghiệm, có thể dùng `.env` local | Env vars/secret manager; không commit secret | Đổi môi trường mà không sửa source và giảm rò rỉ secret |
| Binding/port | Có thể chạy local | `0.0.0.0` và platform `PORT` | Nhận kết nối từ container/network và platform |
| Debug | Reload/debug tiện phát triển | Tắt debug/reload | Tránh lộ thông tin và restart không chủ ý |
| State | Có thể tạm lưu trong RAM | Redis/database dùng chung | Restart/scale không mất session hoặc quota |
| Health | Có thể kiểm tra thủ công | `/health` và `/ready` | Phân biệt process còn sống với instance nhận traffic được |
| Logging | Console phục vụ debug | JSON có cấu trúc, không ghi secret | Tìm kiếm, gom log và điều tra sự cố |
| Shutdown | Có thể dừng trực tiếp | Chờ request đang chạy và đóng tài nguyên | Tránh cắt ngang request khi deploy/restart |

## Part 2: Docker

### Exercise 2.1: Dockerfile questions

1. Base image: ví dụ lab basic dùng `python:3.11`; image production dùng `python:3.11-slim` để giảm phần runtime không cần thiết.
2. Working directory: `/app`, để lệnh cài dependencies và chạy ứng dụng có vị trí rõ ràng trong container.
3. Copy `requirements.txt` và cài dependencies trước `COPY . .`: Docker có thể cache layer cài package khi chỉ source code thay đổi, giúp build nhanh hơn.
4. `.dockerignore` nên loại `.env`, `.git`, `__pycache__`, `.venv`/`venv`, cache và file output; tránh gửi secret/file thừa vào build context và image. File cần đọc/ghi lúc runtime nên mount volume phù hợp, ví dụ `-v ./data:/app/data`.

### Exercise 2.3–2.4: Image và Compose

- Đã build hai image từ Dockerfile Part 2 trên Docker Desktop Linux/amd64; kích thước lấy từ `docker image inspect` (virtual size):

| Image | Kích thước (bytes) | MB (decimal) | MiB |
|---|---:|---:|---:|
| `agent-develop` (single-stage, `python:3.11`) | 1,667,788,091 | 1,667.8 MB | 1,590.5 MiB |
| `agent-production` (multi-stage, runtime `python:3.11-slim`) | 239,815,382 | 239.8 MB | 228.7 MiB |

- Production nhỏ hơn **85.62%** so với Develop, tức Develop lớn khoảng **6.95×**. Công thức: `(1,667,788,091 - 239,815,382) / 1,667,788,091 × 100`.
- Part 6 image riêng có kích thước 273 MB theo `check_production_ready.py`; không dùng số đó thay cho phép so sánh Part 2.
- Stack Part 2 gồm agent, Redis/vector store theo compose mẫu và Nginx reverse proxy/load balancer. Nginx nhận request public, phân phối tới agent; Redis/vector store là dịch vụ phụ trợ. Bài test mẫu dùng `curl http://localhost/health` qua Nginx.

**Công thức khi bổ sung số đo:** chênh lệch (%) = `(size_develop - size_production) / size_develop × 100`.

## Part 3: Cloud Deployment

- Railway URL đã được kiểm tra trong lần chạy trước: https://phamlechuan-2a202603784-production.up.railway.app
- Kết quả kiểm tra URL `/health` ở lần chạy đó: HTTP 200.
- Ảnh minh chứng: [`screenshots/dashboard.png`](screenshots/dashboard.png), [`screenshots/running.png`](screenshots/running.png), [`screenshots/test.png`](screenshots/test.png).
- Ảnh terminal đã xác nhận `/health` và `/ready` trả HTTP 200; lệnh `POST /ask` có API key trả JSON tiếng Việt hợp lệ (xem `screenshots/test.png`).
- Trong Railway, service dùng health check `/health`; cấu hình app lắng nghe `PORT` do platform cấp.
- Railway phù hợp deploy nhanh từ repo và cấu hình service; Render dùng `render.yaml` để khai báo infrastructure dưới dạng YAML. Cả hai cần env vars/secret riêng và health check.
- Cloud Run pipeline mẫu: Cloud Build build image theo commit, push lên registry, sau đó deploy service; cấu hình region/CPU/RAM/min-max instances, lấy secrets từ Secret Manager, và khai báo health/startup probes. `service.yaml` mô tả service để triển khai lặp lại bằng IaC. Phần Cloud Run trong lab là đọc pipeline/config, không phải deploy thực tế.

## Part 4: API Security

### Exercise 4.1–4.3: Test results

| Trường hợp | Kết quả đã xác nhận |
|---|---|
| Thiếu hoặc sai `X-API-Key` | HTTP 401 |
| API key hợp lệ | HTTP 200 |
| Gửi vượt `RATE_LIMIT_PER_MINUTE=5` | HTTP 429 sau 5 request thành công; rate-limit state lưu trong Redis và vẫn còn sau khi restart agent |
| Hết budget | HTTP 402; kiểm tra cost guard với budget xấp xỉ 0 trả 402 từ request đầu tiên |

Các kết quả trên đến từ production readiness check đã chạy đầy đủ trong WSL. Để tạo output `curl -i` cho ba mã HTTP và lưu tại `reports/part4-curl-output.txt`, chạy helper [`04-api-gateway/capture_part4_cloud.ps1`](04-api-gateway/capture_part4_cloud.ps1). Script hỏi API key ở chế độ ẩn, chờ cửa sổ rate limit cũ hết hạn, rồi ghi response; không đưa giá trị key/token vào báo cáo.

### Exercise 4.4: Cost guard và câu hỏi bảo mật

- Cost guard kiểm tra ngân sách trước khi gọi model, cộng chi phí sau lần gọi và từ chối request tiếp theo khi hết hạn mức (HTTP 402). State/quota cần dùng Redis dùng chung khi có nhiều worker/instance; thao tác cập nhật nên atomic để tránh hai request đồng thời cùng vượt ngân sách.
- API key phù hợp cho service-to-service đơn giản; cần lưu dạng secret, phân quyền/hạn mức và rotate khi lộ. JWT phù hợp khi cần identity/claims và token ngắn hạn có chữ ký; phải xác minh chữ ký, issuer/audience và expiration. OAuth2 phù hợp khi cần luồng cấp quyền chuẩn cho nhiều client/người dùng và scope.
- Rate limit chặn tần suất/quá tải (429), cost guard chặn chi tiêu (402). AI request có giá khác nhau nên rate limit không thể thay cost guard; cần cả hai.
- Khi key lộ: revoke/rotate ngay, xóa khỏi cấu hình/source và Git history theo quy trình, kiểm tra log sử dụng bất thường, phát hành key mới qua secret manager và giới hạn quyền/hạn mức.
- Mức `5 request/phút` là cấu hình test của bài lab, không phải mặc định phổ quát; production cần đặt theo năng lực service, chi phí mỗi request và nhu cầu người dùng.

## Part 5: Scaling & Reliability

### Exercise 5.1–5.5: Implementation notes

- `/health` là liveness: process còn sống không; lỗi thường khiến platform restart instance. `/ready` là readiness: instance đã kết nối dependency và có thể nhận traffic chưa; Redis không sẵn sàng thì trả 503 để load balancer ngừng route vào instance đó.
- Graceful shutdown: khi nhận SIGTERM, ngừng nhận request mới, cho request in-flight hoàn tất trong giới hạn thời gian, đóng Redis/connection rồi thoát. Trong WSL production-readiness run, SIGTERM khi có request cho kết quả request HTTP 200 và process exit 0; `docker stop` exit 0 trong 1.3 giây.
- Stateful agent lưu session/quota trong RAM chỉ nhìn thấy state của process đó; request tiếp theo đi sang replica khác sẽ mất context. Lưu state vào Redis cho phép mọi replica đọc/ghi chung và phục hồi sau restart.
- Bài kiểm tra production readiness xác nhận rate-limit state trong Redis còn hiệu lực sau khi restart agent; readiness trả 503 khi Redis mất kết nối trong khi liveness vẫn 200.
- Có số đo scaling production trong [`BENCHMARK_REPORT.md`](BENCHMARK_REPORT.md): 100 users/2 phút, 1 replica đạt 46.30 req/s với p95 2000 ms; 3 replicas đạt 58.10 req/s với p95 720 ms. Đây là benchmark observability production; không phải output `test_stateless.py` của Part 5.
- Đã chạy `test_stateless.py` qua Nginx ở cổng tạm 18080 khi stack có 3 replica và Redis: 5 request được phục vụ bởi **3 instance khác nhau**; history giữ đủ **10 messages** (5 câu hỏi + 5 câu trả lời). Output đầy đủ lưu tại [`reports/part5_stateless.txt`](reports/part5_stateless.txt).

## Part 6: Production-ready agent

### Production readiness check

Lần chạy đầy đủ trong WSL báo: **PASS 12/12 — 41/41 checks passed**.

| Tiêu chí | Kết quả |
|---|---|
| Dockerfile multi-stage, image dưới 500 MB | Đạt; image 273 MB |
| Docker Compose agent + Redis | Đạt |
| `.dockerignore` | Đạt |
| `/health` | Đạt; HTTP 200 |
| `/ready` và kiểm tra Redis | Đạt; healthy 200, Redis down 503 |
| API key authentication | Đạt; thiếu/sai 401, đúng 200 |
| Rate limiting lưu trong Redis | Đạt; trả 429 sau 5 request và giữ state sau restart |
| Cost guard | Đạt; trả 402 khi budget cạn |
| Environment configuration | Đạt |
| Structured JSON logging | Đạt; 7 dòng JSON hợp lệ |
| Graceful shutdown | Đạt; SIGTERM exit 0, Docker stop exit 0 trong 1.3 giây |
| Railway/Render configuration | Đạt |

> Bản output đầy đủ được người học cung cấp trong hội thoại; phần checklist được tóm tắt ở bảng trên. Nếu rubric yêu cầu ảnh terminal, bổ sung ảnh vào `screenshots/production-readiness.png`.

### AI usage log

- Dùng AI để đọc output production readiness, xác định nguyên nhân các kiểm tra chưa chạy được lúc đầu (dependencies chưa cài trong Python đang dùng và Docker Hub rate limit), hướng dẫn chạy trong WSL, rồi rà soát checklist nộp bài.
- AI hỗ trợ diễn giải và chuẩn bị tài liệu; kết quả PASS 12/12 là output do người học chạy trên máy trong WSL.

## Part 7: Benchmark & Observability

Đã chạy benchmark/eval và fault-injection observability. Số liệu chi tiết, cách chạy, phân tích và giới hạn được ghi trong [`BENCHMARK_REPORT.md`](BENCHMARK_REPORT.md).

- Eval v1: 1/23 câu đúng (4.35%), quality gate FAIL.
- Eval v2 sau khi bổ sung knowledge base JWT và Kubernetes HPA: 23/23 câu đúng (100%), quality gate PASS; cost/request đúng trung bình khoảng `$0.00003469`, p95 khoảng `248.1 ms`.
- Load test develop với 300 request mỗi mức: concurrency 1/10 đạt p95 lần lượt `238.7/268.7 ms`; concurrency 50/100 vượt SLO p95 500 ms (`4102.6/5869.9 ms`). Không ghi nhận request lỗi trong các lượt này.
- Tail latency với 1,000 request: slow rate 0%/3%/10% cho p95 `308.6/381.3/1703.9 ms`; p99 `505.6/1737.9/1738.2 ms`.
- Production scaling, 100 users trong 2 phút: 1 replica đạt `46.30 req/s`, p95 `2000 ms`, lỗi `1.10%`; 3 replicas đạt `58.10 req/s`, p95 `720 ms`, lỗi `1.01%`.
- Prometheus đã xác nhận alert firing cho high error rate, high latency, LLM cost burn rate và instance down. Các lượt error/latency/cost dùng fault injection có chủ đích.
- Bằng chứng được lưu trong `reports/`, `benchmark-results/` và `screenshots/` ở thư mục gốc.
- Ảnh Jaeger lỗi đã có chi tiết span `/ask` 503 và event `exception`; ảnh Jaeger trace chậm vẫn cần thay bằng trang chi tiết span LLM chậm (ảnh hiện tại là danh sách trace). Alert “AGENT_VERSION=v1” không chạy riêng; phần regression được đánh giá qua eval v1/v2.

