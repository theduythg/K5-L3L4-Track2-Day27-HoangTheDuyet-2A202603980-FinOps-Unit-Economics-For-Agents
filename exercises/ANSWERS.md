# Bài làm Ngày 27 · FinOps

Họ tên: Hoàng Thế Duyệt
Mã sinh viên: 2A202603980

Các phép tính dùng dữ liệu, đơn giá và cấu hình giả lập của Lab 27. Chi phí tính bằng USD.

## Bài 1 · Unit economics

1. Mỗi lần gọi Sonnet tốn **$0.0100**, còn Haiku tốn **$0.0005**, rẻ hơn **20 lần**. Sau khi tính cả tool và chuyển cho nhân viên, Sonnet tốn **$0.1652** và Haiku tốn **$0.6486** trên mỗi ticket agent giải quyết, tức Haiku đắt khoảng **3,93 lần**. Ở cấu hình Haiku, 30 lần chuyển cho nhân viên chiếm **$45 trên tổng $45.40**.
2. Gọi `h` là chi phí mỗi lần chuyển cho nhân viên. Tổng chi phí chưa tính nhân viên của Sonnet là $3.20, Haiku là $0.40. Giải `(3.20 + 8h) / 92 = (0.40 + 30h) / 70` được **`h ≈ $0.0851`**. Trên mức này, Sonnet rẻ hơn trên mỗi ticket agent giải quyết.
3. Requests served đo lưu lượng xử lý, kể cả request cuối cùng phải chuyển cho nhân viên. Một request của khách có thể phát sinh nhiều lần gọi model và retry, còn chi phí trên token chỉ phản ánh phần model. Lấy tổng chi phí model, tool và nhân viên của cả ticket thành công lẫn thất bại rồi chia cho số ticket agent tự giải quyết sẽ gắn chi phí với kết quả.

## Bài 2 · Visibility & attribution

1. Trong log prod, **acme** đứng đầu các tenant đã xác định với **$0.1320 (40,8%)**, kế đến là lawfirm với $0.1160. Nhóm chưa gán tenant là **$0.0270 (8,3%)**, đủ để thay đổi thứ hạng nếu toàn bộ khoản đó thuộc lawfirm. Tỷ lệ spend thiếu một trong ba tag bắt buộc là **5,8%** vì tenant được đo riêng.
2. Gateway lấy `user_id` từ danh tính đã xác thực hoặc service account của tác vụ nền, `feature` từ route đã đăng ký, và `model` từ quyết định routing thực tế. Kiểm tra đủ ba giá trị trước khi gọi provider. Các luồng hợp lệ như tác vụ nền cần được khai báo danh tính và route trong cấu hình để qua cùng quy tắc.
3. Bắt đầu bằng **showback** để các đội đối chiếu luồng chi tiêu, sửa mapping tenant và kiểm tra mục chưa gán trước khi tính chargeback. Rủi ro là đội sử dụng có thể chậm xử lý mức chi cao vì báo cáo chưa ảnh hưởng trực tiếp đến ngân sách của họ.

## Bài 3 · Routing & cascade theo Pareto

1. Với chi phí nhân viên bằng 0 và gate 90%, chọn ngưỡng **0.6**. Cascade giải quyết **905/1.000 ticket**, chuyển **17,4%** lên Sonnet và tốn **$0.00199/resolved**. Sonnet-only giải quyết **983/1.000** và tốn **$0.00819/resolved**. Mức tiết kiệm tính từ số chưa làm tròn là **75,6%**.
2. Với **$1.50** cho mỗi ticket cần nhân viên, ngưỡng rẻ nhất trong các cascade đạt gate là **1.0**. Nó còn 17 ticket cần nhân viên, so với 95 tại ngưỡng 0.6. Chi phí lần lượt là **$0.03454** và **$0.15945/resolved**. Sonnet-only vẫn rẻ hơn ở **$0.03413/resolved**.
3. Với chi phí nhân viên bằng 0, cascade đắt hơn Sonnet-only tại **1.0**. Mọi ticket gọi cả Haiku lẫn Sonnet với tỷ lệ giải quyết bằng baseline, nên mỗi ticket chịu thêm chi phí Haiku. Với chi phí nhân viên $1.50, mọi ngưỡng đã quét đều đắt hơn Sonnet-only.
4. Dùng ticket thật đã gắn nhãn, có đủ nhóm nghiệp vụ, ngôn ngữ và mức độ khó. Kiểm độ tin cậy của confidence theo từng nhóm, lỗi ở luồng nghiệp vụ quan trọng, tỷ lệ chuyển cho người, tổng chi phí và p95 latency/TTFT. Chạy thử trên một phần nhỏ lưu lượng rồi đối chiếu với Sonnet-only trước khi mở rộng.

Biểu đồ dùng toàn bộ 11 ngưỡng và đánh dấu gate 90% cùng baseline Sonnet-only. Khi xét chung với baseline, ngưỡng 1.0 bị Sonnet-only trội hơn vì cùng đạt 98,3% nhưng đắt hơn. [Biểu đồ Pareto](pareto.png) · [Số liệu quét ngưỡng](pareto.csv)

## Bài 4 · Prompt caching

1. Với Sonnet, hit rate hòa vốn là **20,8%** ở TTL 5 phút và **51,3%** ở TTL 1 giờ. TTL 1 giờ đáng trả thêm khi lưu lượng thực tế có đủ lượt dùng lại prefix sau phút thứ năm để giá prefix kỳ vọng thấp hơn TTL 5 phút. Ví dụ, nếu hit rate của TTL 5 phút là 80%, TTL 1 giờ cần vượt khoảng **87,7%** để rẻ hơn.
2. Mã đơn khác nhau ngay ở segment đầu làm đổi toàn bộ khóa prefix tại breakpoint. Do đó prefix ổn định ở phía sau cũng phải ghi lại và trả write premium. Bộ mẫu cho **2/10 hit** khi đặt mã đơn đầu tiên, vì chỉ có hai lượt lặp mã, so với **9/10 hit** khi đặt phần ổn định trước.
3. Với hit rate 80%, phần output 500 token của Sonnet tốn **$0.005** trên tổng **$0.01004**, tức **49,8%**. Bước tiếp theo là đo tác động khi giảm độ dài câu trả lời hoặc giới hạn output theo loại ticket, rồi kiểm tra lại tỷ lệ resolve.
4. (Tùy chọn) Chạy **llama.cpp b12644** với SmolLM2-135M-Instruct Q4_K_M, 4 luồng CPU trên AMD Ryzen 5 7235HS. Mỗi layout có 12 cặp request mồi và request đo, với mã đơn thay đổi trong mỗi cặp. Gọi là hit khi server tái sử dụng ít nhất 713 token, tương đương 90% khối chính sách 792 token sau khi làm tròn lên. TTFT đo từ lúc gửi request đến khi nhận token đầu qua luồng phản hồi.

   | Layout | Hit | Token cache trung vị | TTFT p50 | TTFT p95 |
   |---|---:|---:|---:|---:|
   | Prefix ổn định đứng đầu | 12/12 (100%) | 795 | 73,2 ms | 132,3 ms |
   | Mã đơn đứng đầu | 0/12 (0%) | 3 | 1.673,9 ms | 2.469,5 ms |

   Đặt prefix ổn định trước giúp TTFT trung vị thấp hơn khoảng **22,9 lần** trên cấu hình này. Lượt đo nào cũng đổi mã đơn, nên kết quả 0% ở layout mã đơn đứng đầu khác với mô phỏng Python, nơi hai mã đơn lặp lại. Cỡ mẫu nhỏ, đặc biệt khi diễn giải p95. [Dữ liệu 24 lượt đo](prompt_cache_llama.csv) · [Script đo](ex04_prompt_caching/benchmark_llama.py) · [Bản phát hành llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b12644) · [Mô hình GGUF](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF)

## Bài 5 · Semantic-cache trap

1. Ở ngưỡng **0.85**, có **8 hit, 7 hit sai**, tức false-hit rate **87,5%**. Khách có thể nhận trạng thái giao hàng của một đơn khác và bị lộ dữ liệu đơn hàng. Entity guard giữ lại **1 hit đúng** và loại hết 7 hit sai trong mẫu này.
2. Ngưỡng **0.95** cho **0 hit**, nên mất cả lợi ích cache ở các cặp có cùng đáp án. Ở ngưỡng **0.90**, vẫn có **6 hit sai trong 7 hit**. Cần đo đồng thời cả hit đúng và hit sai khi chọn ngưỡng.
3. Guard tìm các từ có chữ số nên bỏ sót phủ định, ngày viết bằng chữ hoặc các tên khác nhau cùng dùng một mã. Hai câu đều có mã đơn giống nhau nhưng hỏi “đã giao” và “chưa giao” vẫn có thể lọt qua điều kiện entity.
4. (Tùy chọn) Đo embedding học sẵn **multilingual-e5-small** cục bộ qua ONNX INT8, bản xuất `761b726dd34f`, trên cùng 16 cặp. Dùng tiền tố `query: ` cho cả hai câu và lấy trung bình vector token theo attention mask. Kết quả dưới đây dùng E5 vì môi trường chưa có Gemini API key.

   | Embedding | Cosine trung bình, paraphrase | Cosine trung bình, near-miss | Hit đúng ở 0.85 | Hit sai ở 0.85 |
   |---|---:|---:|---:|---:|
   | Character trigram | 0,7468 | 0,8981 | 1 | 7 |
   | Multilingual E5 | 0,9693 | 0,9579 | 8 | 8 |

   E5 giữ được cả 8 paraphrase ở ngưỡng 0.85. False-hit rate giảm từ 87,5% xuống 50% vì có nhiều hit đúng hơn, trong khi **số hit sai tăng từ 7 lên 8**. Ngưỡng 0.95 vẫn còn **6 hit sai trên 13 hit**. Kết hợp E5 với entity guard ở 0.85 giữ cả **8 hit đúng** và loại hết hit sai trong tập mẫu. [Điểm của từng cặp](local_embeddings.csv) · [Script đo](ex05_semantic_cache_trap/benchmark_embeddings.py) · [Model card E5](https://huggingface.co/intfloat/multilingual-e5-small) · [Bản xuất ONNX](https://huggingface.co/Xenova/multilingual-e5-small)

## Bài 6 · Log sampling

1. Từ **50.000 log** còn **8.538**, giảm **5,86 lần** và giữ đủ **98/98 ERROR**. Thử ở quy mô một triệu log 4 KB mỗi ngày, chi phí theo bảng giá của bài giảm từ **$2.10 xuống $0.36/ngày**. Mức giảm thấp hơn 10 lần vì toàn bộ log đi kèm trace lỗi, chậm và đắt đều được giữ.
2. Bucket ổn định theo trace ID khiến các log cùng mức của một trace được quyết định nhất quán. Trace được chọn giữ DEBUG cũng giữ INFO, nên người điều tra có thể xem diễn biến theo thứ tự.
3. Head sampling chọn từ lúc request bắt đầu, khi latency và tổng chi phí còn chưa biết. Nó có thể loại một request trông bình thường rồi về sau chậm do retry hoặc vượt $1 do gọi thêm model hay tool.
4. Chia mẫu trace bình thường theo feature, giữ ngân sách log tổng và tăng tỷ lệ cho feature cần điều tra trong một khoảng thời gian. Giữ nguyên quy tắc bảo toàn trace bất thường và theo dõi log ingest/index để dừng tăng mẫu khi chạm ngân sách.

## Bài 7 · Cut-validation gate

1. **100% Haiku** rẻ nhất ở **$0.00049/resolved**, giảm khoảng **94%** so với baseline, nhưng eval **0.818** thấp hơn sàn **0.900** và giảm **10,2 điểm phần trăm** so với baseline **0.920**. Cascade ngưỡng **0.6** là ứng viên duy nhất qua gate, tiết kiệm khoảng **75,7%** theo dữ liệu bài 7.
2. Scale-to-zero có p95 TTFT **8.900 ms** so với SLO **800 ms**, và p95 latency **9.400 ms** so với giới hạn **4.000 ms**. Làm nóng một replica trước các khung giờ có lưu lượng dự kiến và chỉ scale về 0 ở giờ ít request. Để giữ hơn nửa khoản tiết kiệm ban đầu `$0.00819 − $0.00680 = $0.00139/resolved`, phần giữ replica phải tốn dưới **$0.000695/resolved**, đưa tổng chi phí xuống dưới **$0.007495/resolved**. Chạy lại trên lưu lượng đại diện để xác nhận cả hai p95 đạt SLO và chi phí nằm trong ngân sách.
3. Candidate đặt order ID đầu prompt có chất lượng và tốc độ đạt yêu cầu nhưng chi phí tăng từ **$0.00819 lên $0.00910/resolved**, khoảng **11,1%**. Một thay đổi qua được các SLO vẫn cần giảm chi phí để đạt mục tiêu của đợt tối ưu này.
4. Gắn gate vào CI trước khi đổi model, ngưỡng router hoặc chính sách cache, và chạy lại trên số liệu từ đợt triển khai thử trước khi mở rộng. Nếu cần ngoại lệ, yêu cầu người chịu trách nhiệm dịch vụ và người phụ trách chỉ số bị vi phạm phê duyệt, ghi lý do, thời hạn, người theo dõi và điều kiện rollback.
