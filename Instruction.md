<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# tôi muốn viết skill cho antigravity để đọc file pdf (và dịch sang tiếng Việt nếu là ngôn ngữ khác), pdf có thể là có layer text hoặc không, sau đó chuyển đổi trình bày lại sang ebook epub với format đẹp, đầy đủ hình ảnh đúng vị trí, chuẩn chỉnh. Hãy nghiên cứu sâu rộng.

Có, nhưng để làm **đúng chuẩn** thì skill này nên được thiết kế như một pipeline nhiều tầng, không phải một lệnh “convert PDF sang EPUB” đơn giản. Với PDF scan hoặc PDF không có text layer, nút thắt chính là OCR; với PDF có text layer, nút thắt chính lại là trích xuất cấu trúc, giữ ảnh đúng chỗ, rồi tái dựng HTML/CSS trước khi đóng gói thành EPUB.[^1_1][^1_2]

## Kiến trúc

Từ những gì công khai về hệ sinh thái Antigravity, skill nên được viết như một extension dạng file/markdown, xoay quanh định nghĩa SKILL.md và workflow rõ ràng thay vì để agent “tự ứng biến” cho toàn bộ bài toán.[^1_3][^1_4]
Về engine tài liệu, PyMuPDF phù hợp làm lõi vì được mô tả là thư viện hiệu năng cao cho trích xuất, phân tích, chuyển đổi tài liệu và hỗ trợ nhiều định dạng, trong đó có EPUB; còn pypdfium2 hữu ích cho nhánh render trang PDF sang ảnh khi cần OCR hoặc đối chiếu bố cục.[^1_5][^1_2]


| Tầng | Việc nên làm |
| :-- | :-- |
| Nhận diện PDF | Dùng PyMuPDF để đo mật độ text, số block, số ảnh; nếu text gần như rỗng thì chuyển sang nhánh OCR. [^1_2] |
| OCR | Với PDF scan hoặc ảnh chụp, dùng OCRmyPDF/Tesseract để tạo searchable text layer trước khi xử lý sâu hơn. [^1_1][^1_6] |
| Dịch | Dịch theo block/đoạn sau khi đã giữ được thứ tự đọc và toạ độ tương đối, tránh dịch theo toàn trang vì dễ làm lệch chú thích, bảng và chú giải. |
| Dựng EPUB | Tạo XHTML + CSS + asset manifest, rồi đóng gói EPUB; PyMuPDF hỗ trợ làm việc với EPUB như một định dạng tài liệu, còn các bộ chuyển kiểu Calibre phù hợp hơn như baseline chứ không đủ để “format đẹp” theo yêu cầu cao. [^1_2][^1_1] |

## Hai chế độ EPUB

Nếu mục tiêu là ebook để đọc thoải mái trên máy đọc sách, mode mặc định nên là reflowable EPUB: tái dựng semantic HTML, chia heading, đoạn, chú thích ảnh, footnote và mục lục.
Nếu mục tiêu là giữ bố cục gần như nguyên bản, nhất là với sách scan, tạp chí, sách nhiều box/sidebar hoặc minh hoạ dày, bạn nên có thêm mode hybrid hoặc fixed-layout; dấu hiệu thực tế là các công cụ chuyển PDF sang EPUB thường phải có tuỳ chọn “insert pages as images” để giữ hình và bố cục khi reflow thuần không đủ trung thực.[^1_7]

Tôi khuyên chia rõ 3 profile đầu ra: `reflow`, `hybrid`, `fixed`. `reflow` ưu tiên đọc tốt; `hybrid` giữ ảnh đúng vị trí tương đối bằng anchor + block wrapper; `fixed` dùng khi trang gốc quan trọng hơn tính co giãn chữ.

## Xử lý OCR và dịch

Nguồn thực tế về chuyển scanned PDF sang EPUB đều chỉ ra rằng vấn đề lớn nhất không phải “đổi đuôi file”, mà là OCR chính xác để biến ảnh thành lớp text có thể tìm kiếm và biên tập.[^1_8][^1_1]
PyMuPDF cũng ghi nhận tích hợp theo hướng Tesseract OCR, và khi đi nhánh này bạn cần chuẩn bị dữ liệu ngôn ngữ OCR đúng cách, gồm cả cấu hình `TESSDATA_PREFIX` trong môi trường chạy.[^1_6]

Để dịch sang tiếng Việt, skill nên dịch sau bước chuẩn hoá layout chứ không dịch trực tiếp raw OCR. Cách an toàn là giữ song song `source_text`, `vi_text`, `bbox`, `page_no`, `reading_order`, rồi chỉ dựng EPUB từ lớp đã được QA; như vậy bạn mới sửa lỗi OCR, xuống dòng, tên riêng và chú thích ảnh mà không phá bố cục.

## Thiết kế skill Antigravity

Phần công khai về Antigravity mô tả skills là các extension dạng file định nghĩa hành vi cho agent, nên skill của bạn cần viết rất chặt về “khi nào dùng”, “đầu vào”, “các bước”, “điều kiện dừng”, và “chuẩn đầu ra”.[^1_4]
Tài liệu manual công khai của một bộ skills cũng cho thấy cách tiếp cận theo catalog kỹ năng chuyên biệt là khả thi, nghĩa là bạn nên tách skill này thành một skill chính và vài sub-skill nội bộ như `detect-pdf-type`, `ocr-pdf`, `translate-blocks`, `rebuild-epub`, `qa-epub`.[^1_3]

Một contract đầu vào tốt nên có:

- `pdf_path`
- `target_lang=vi`
- `mode=reflow|hybrid|fixed`
- `force_ocr=true|false`
- `ocr_langs`
- `preserve_images=true`
- `max_pages_per_batch`
- `qa_level=fast|strict`

Một contract đầu ra tốt nên có:

- `book.epub`
- thư mục `assets/`
- `toc.json`
- `page_map.json` để map trang PDF gốc sang spine/item EPUB
- `qa_report.json` với lỗi OCR, ảnh thiếu, block không neo được, trang phải fallback sang image-page


## Chất lượng và rủi ro

Bạn sẽ không đạt “đẹp, chuẩn, đủ ảnh, đúng vị trí” nếu thiếu một lớp QA tự động. Ít nhất nên kiểm 5 thứ: số ảnh trước/sau chuyển đổi, tỷ lệ text bị OCR confidence thấp, thứ tự đọc theo block, chênh lệch độ dài bản dịch, và số trang phải fallback sang ảnh nguyên trang.

Về công nghệ, bộ tối thiểu đáng tin là: PyMuPDF cho parse/extract và thao tác tài liệu đa định dạng, pypdfium2 cho render trang, Tesseract hoặc OCRmyPDF cho scan/no-text PDF, rồi một tầng dựng XHTML/CSS/OPF/NCX-EPUB thật sự thay vì chỉ gọi bộ convert chung.[^1_2][^1_1][^1_5][^1_6]
Nếu làm nghiêm túc, đây nên là skill “pipeline có trạng thái” chứ không phải “prompt lớn một lần”, vì chỉ riêng nhánh PDF scan đã cần OCR trước rồi mới chuyển tiếp sang EPUB.[^1_1]

Bạn muốn tôi viết luôn bản thiết kế `SKILL.md` hoàn chỉnh cho Antigravity, kèm workflow, prompt điều phối và skeleton Python cho pipeline này chứ?
<span style="display:none">[^1_10][^1_11][^1_12][^1_13][^1_14][^1_15][^1_9]</span>

<div align="center">⁂</div>

[^1_1]: https://www.reddit.com/r/ebooks/comments/1shulfc/help_converting_image_pdf_book_into_epub/

[^1_2]: https://pymupdf.readthedocs.io/en/latest/about.html

[^1_3]: https://github.com/guanyang/antigravity-skills/blob/main/docs/Antigravity_Skills_Manual.en.md

[^1_4]: https://vertu.com/lifestyle/mastering-google-antigravity-skills-the-ultimate-guide-to-extending-agentic-ai-in-2026

[^1_5]: https://stackoverflow.com/questions/78641381/display-pdf-without-pymupdf

[^1_6]: https://pypi.org/project/PyMuPDF/1.20.2/

[^1_7]: https://online2pdf.com/pdf-to-epub

[^1_8]: https://pdf.wondershare.com/how-to/convert-scanned-pdf-to-epub.html

[^1_9]: https://www.scribd.com/document/1015520237/Antigravity-Awesome-Skills-Summary

[^1_10]: https://www.reddit.com/r/google_antigravity/comments/1rqlszy/antigravity_spends_minutes_manually_reading_pdfs/

[^1_11]: https://mattwaite.github.io/posts/2025-11-24-parsing-pdfs-with-antigravity/

[^1_12]: https://www.scribd.com/document/1008797697/Antigravity-Skills-Guide

[^1_13]: https://github.com/guanyang/antigravity-skills

[^1_14]: https://www.datastudios.org/post/google-antigravity-pdf-reading-capabilities-workflow-behavior-and-document-processing-limits

[^1_15]: https://cloudconvert.com/pdf-to-epub


---

# chưa thực hiện ngay, cứ nghiên cứu tiếp về mặt kỹ thuật

Về mặt kỹ thuật, bài toán này thực chất là một hệ thống **document understanding + translation + ebook production**, không phải chỉ là OCR rồi đóng gói EPUB. Muốn làm tốt, skill cần phân rã thành các pha độc lập: phân loại PDF, trích xuất cấu trúc, OCR có điều kiện, dịch theo đơn vị bố cục, rồi tái dựng EPUB 3 với navigation, semantics, ảnh và page-map.[^2_1][^2_2][^2_3]

## Phân loại PDF

Bước đầu tiên nên là nhận diện kiểu PDF để chọn pipeline phù hợp, vì PDF có text layer và PDF scan là hai thế giới gần như khác nhau. PyMuPDF có cả nhánh trích xuất text gốc lẫn OCR dựa trên Tesseract, nên nó phù hợp làm “bộ điều phối parse” hơn là chỉ dùng như một thư viện đọc text đơn giản.[^2_4][^2_1]

Một heuristic thực dụng nên đo:

- Số ký tự text/native text blocks trên mỗi trang.
- Tỷ lệ diện tích ảnh so với diện tích trang.
- Số font/span phát hiện được.
- Mật độ ký tự sau `page.get_text()` so với sau OCR mẫu một vùng nhỏ.
- Số cột, block rời rạc, bảng, caption, header/footer lặp lại.

Nếu native text dày, thứ tự block hợp lý và ảnh chỉ chiếm phần nhỏ, đi nhánh “native extraction”. Nếu text gần như rỗng hoặc chỉ có vài token rác, đi nhánh “scan/OCR”. Nếu là mixed PDF, nên xử lý **theo từng trang**, không theo cả file, vì OCRmyPDF hỗ trợ bỏ qua các trang đã có text bằng `--skip-text`, rất hợp cho tài liệu lai.[^2_5][^2_6]

## OCR pipeline

PyMuPDF xác nhận OCR của họ dựa trên Tesseract và cần Tesseract cài riêng; ngoài ra còn có khả năng dò thư mục `tessdata`, tức là skill của bạn cần kiểm tra dependency và environment ngay từ đầu thay vì để lỗi nổ ở giữa pipeline.[^2_7][^2_4]
Với PDF scan, cách an toàn nhất thường là tạo searchable PDF trước bằng OCRmyPDF, vì công cụ này thêm text layer vào PDF hiện có và giữ cấu trúc PDF gốc tốt hơn so với việc bạn tự render toàn bộ sang ảnh rồi ghép lại bằng tay.[^2_8][^2_5]

OCR tốt không chỉ phụ thuộc engine mà còn phụ thuộc **preprocessing**:

- Deskew trang trước OCR; tài liệu scan lệch góc làm giảm độ chính xác OCR đáng kể.[^2_9][^2_10]
- Dùng thresholding, blur nhẹ, morphology để gom dòng/chặn nhiễu trước khi OCR.[^2_9]
- Chọn DPI hợp lý khi render OCR, thường 300 DPI là điểm cân bằng tốt cho tài liệu.[^2_11]
- Chọn PSM theo kiểu trang; Tesseract có 14 page segmentation modes và mode sai có thể làm mất nhiều text.[^2_12][^2_13]

Điểm này cực quan trọng: có case thực tế PyMuPDF OCR mặc định cho kết quả thiếu text đáng kể so với việc gọi Tesseract trực tiếp với `--psm 11`, đặc biệt khi văn bản rời rạc như form hay layout không chuẩn.[^2_11]
Nghĩa là skill của bạn không nên “chốt cứng” một mode OCR. Nó cần chiến lược động:

- `psm 3` hoặc tương đương cho trang văn bản thông thường.[^2_14][^2_12]
- `psm 4/6` cho trang một cột hoặc block đều.[^2_14]
- `psm 11/12` cho sparse text, chú thích rải rác, ảnh có text, biểu mẫu hoặc layout phân mảnh.[^2_12][^2_14]
- OSD/orientation detection khi nghi ngờ trang xoay.[^2_13][^2_12]


## Trích xuất cấu trúc

Muốn lên EPUB đẹp thì không thể chỉ lấy plain text; bạn cần giữ **reading order**, block hierarchy, caption, heading, footnote, table boundary và vị trí ảnh. Các tài liệu về parser PDF hiện đại nhấn mạnh việc trích section, heading, paragraph, table theo ngữ cảnh thay vì chỉ nối line theo thứ tự xuất hiện trong file.[^2_15][^2_16]

Về mặt kỹ thuật, nên tạo một intermediate representation, ví dụ:

- `Document`
- `Page`
- `Block`
- `Span`
- `Figure`
- `Table`
- `Footnote`
- `HeaderFooter`

Mỗi node nên có:

- `id`
- `page_no`
- `bbox`
- `reading_order`
- `type`
- `style_features` như font size, weight, alignment
- `text_source` là native hay OCR
- `confidence`
- `image_ref`
- `links_to` cho caption-figure, footnote-anchor, table-caption

Đây là chỗ PyMuPDF và pypdfium2 bổ trợ nhau khá tốt: PyMuPDF mạnh ở extraction và metadata, còn pypdfium2 được đánh giá tốt trong một số benchmark alignment/layout nên hữu ích cho render đối chiếu và fallback page-image.[^2_16]

## Suy luận heading và ngữ nghĩa

Để EPUB đọc tốt, skill phải suy ra semantic structure từ PDF vốn gần như không có semantics. Điều này thường phải kết hợp:

- Font size tương đối trong toàn tài liệu.
- Font weight/italic/small caps.
- Khoảng trắng trên/dưới block.
- Vị trí block trên trang.
- Mẫu đánh số chương, mục, tiểu mục.
- Sự lặp lại header/footer để loại bỏ nhiễu.

Bạn không cần hoàn hảo 100%, nhưng cần một scorer để phân loại block thành `h1/h2/h3/p/blockquote/list-item/caption/footnote`. Nếu không có tầng này, EPUB kết quả sẽ chỉ là một đống đoạn văn có ảnh chen giữa.

## Ảnh và vị trí ảnh

Giữ “đầy đủ hình ảnh đúng vị trí” là phần khó nhất của reflowable EPUB. EPUB reflow không có khái niệm “toạ độ tuyệt đối trang giấy” như PDF, nên bạn phải chuyển “đúng vị trí” thành “đúng ngữ cảnh đọc”: ảnh phải nằm gần đoạn giới thiệu/caption tương ứng, theo đúng thứ tự đọc.[^2_17][^2_18]

Vì vậy nên tách 3 chiến lược:

1. Ảnh inline giữa các đoạn khi figure nằm trong luồng nội dung.
2. Ảnh block với caption và class CSS riêng khi là minh hoạ lớn.
3. Fallback cả trang thành image-page hoặc fixed-layout chapter khi bố cục phức tạp, ví dụ tạp chí, comic, sách giáo khoa nhiều box. EPUB 3 fixed layout được thiết kế đúng cho loại nhu cầu này và đặc tả có metadata riêng cho fixed rendering dimensions và hành vi trình bày.[^2_19][^2_18][^2_17]

Một policy thực dụng:

- Nếu trang có 1–2 ảnh và text tuyến tính, reflow.
- Nếu trang có nhiều callout, ảnh chồng text, nhiều cột bất đối xứng, dùng hybrid.
- Nếu trang là poster/comic/magazine spread, fixed-layout.


## Dịch sang tiếng Việt

Dịch nên xảy ra sau khi đã có block structure tương đối ổn định, không nên dịch trực tiếp trên raw OCR output. Lý do là translation làm thay đổi độ dài câu, ngắt đoạn, và có thể làm hỏng mapping giữa caption, footnote, figure nếu bạn chưa cố định reading order.

Pipeline tốt cho dịch:

1. Chuẩn hoá text theo block.
2. Phát hiện ngôn ngữ theo block/chapter, không chỉ cả tài liệu.
3. Dịch từng đơn vị semantic, ví dụ đoạn, heading, caption, footnote.
4. Giữ song song `source_text` và `translated_text`.
5. Reconcile các entity như tên riêng, thuật ngữ, đơn vị đo, tham chiếu chéo.
6. Chạy QA dựa trên độ dài, số câu, ký hiệu toán, danh sách, footnote marker.

Một rủi ro lớn là OCR lỗi rồi mới dịch, khiến lỗi bị “hợp thức hoá” sang tiếng Việt. Vì thế mỗi block nên có `ocr_confidence` và policy như:

- Confidence cao: dịch tự động.
- Confidence trung bình: dịch nhưng đánh dấu review.
- Confidence thấp: fallback giữ nguyên ảnh crop hoặc chèn bản gốc bên cạnh.


## Dựng EPUB 3

EPUB tốt không chỉ là zip vài file HTML. Theo EPUB Packages 3.2, bạn cần manifest, spine, và đúng một Navigation Document được đánh dấu bằng thuộc tính `nav`; thứ tự đọc được xác định bởi spine chứ không phải thứ tự item trong manifest.[^2_2]
Với Python, EbookLib có thể đọc/ghi EPUB2/EPUB3 và hỗ trợ add chapter, image, nav, ncx, css, nên rất hợp làm lớp đóng gói cuối, nhưng phần “đẹp” vẫn phải do bạn dựng XHTML/CSS chuẩn từ trước.[^2_20][^2_21]

Từ góc nhìn implementation, skill nên tự tạo:

- `content.opf`
- Navigation Document (`nav.xhtml`)
- Các chapter XHTML
- CSS chính cho typography/layout
- Assets ảnh theo thư mục riêng
- Có thể thêm `page-list` để map về trang PDF gốc nếu cần điều hướng đối chiếu.[^2_3][^2_2]

Nếu bạn muốn thêm audio hoặc sync text-audio về sau, EPUB Media Overlays yêu cầu thứ tự phần tử trong overlay phải khớp với reading order của content document, nên việc gán ID nhất quán cho paragraph/span ngay từ đầu là đầu tư rất đáng giá.[^2_22][^2_23][^2_24]

## Accessibility

Nếu mục tiêu là EPUB “chuẩn chỉnh”, accessibility không nên là phần phụ. Hướng dẫn về accessible EPUB nhấn mạnh semantic HTML5, navigation đầy đủ, logical reading order, landmarks và alt text cho hình ảnh.[^2_25][^2_26][^2_3]
Điều này tác động ngược lên pipeline PDF của bạn: skill không chỉ cần “thấy ảnh”, mà còn nên:

- Sinh `alt` từ caption nếu đủ tin cậy.
- Nếu không có caption, dùng mô tả ngắn kiểu “Minh hoạ trang X”.
- Tạo landmarks cho cover, toc, bodymatter, appendix nếu phát hiện được.
- Bảo toàn heading hierarchy chuẩn.


## QA và đánh giá

Một hệ thống như thế này bắt buộc phải có QA định lượng. Tôi khuyên ít nhất 4 tầng:

1. Parse QA

- Số block/page, tỷ lệ header-footer bị loại, số ảnh bắt được, số bảng bắt được.

2. OCR QA

- Character confidence, word confidence, tỷ lệ ký tự lạ, tỷ lệ trang phải OCR fallback khác mode.[^2_11][^2_12]

3. Translation QA

- Chênh lệch độ dài bất thường, mất số tham chiếu, mất bullet/list marker, mất inline math/code.

4. EPUB QA

- File hợp lệ, nav hợp lệ, ảnh không đứt link, spine đầy đủ, chapter render đúng, reading order hợp lý.[^2_2][^2_20]

Một cách chấm điểm hữu ích là tạo `page fidelity score` gồm:

- Text coverage.
- Figure coverage.
- Caption attachment accuracy.
- Reading order accuracy.
- Semantic structure confidence.
- Translation completeness.


## Kiến trúc pipeline đề xuất

Tôi sẽ thiết kế skill theo kiến trúc nhiều worker như sau:


| Stage | Input | Output | Công nghệ chính |
| :-- | :-- | :-- | :-- |
| Detect | PDF gốc | Hồ sơ tài liệu/trang | PyMuPDF [^2_27][^2_1] |
| Normalize | PDF/ảnh trang | PDF đã clean/searchable | OCRmyPDF, OpenCV, Tesseract [^2_5][^2_9][^2_28] |
| Parse | PDF đã chuẩn hoá | IR dạng block/layout | PyMuPDF, có thể render đối chiếu bằng pypdfium2 [^2_16] |
| Semantics | IR | Heading/list/caption/table/footnote | Rule engine + scorer dựa style/layout [^2_15] |
| Translate | IR semantic | IR song ngữ hoặc tiếng Việt | Engine dịch ngoài, theo block |
| Compose | IR cuối | XHTML/CSS/assets/nav | custom generator + EbookLib [^2_20][^2_21] |
| Validate | EPUB | report + EPUB final | EPUB checks + heuristics [^2_2][^2_3] |

## Các quyết định kỹ thuật quan trọng

Các điểm cần chốt trước khi viết skill:

- Skill có cho phép fallback fixed-layout không, hay bắt buộc reflow mọi thứ.
- Dịch giữ song ngữ hay chỉ xuất tiếng Việt.
- Ưu tiên fidelity bố cục hay ưu tiên readability trên e-reader.
- Có xử lý bảng bằng HTML table thật không, hay render bảng thành ảnh khi quá phức tạp.
- Có page-map về PDF gốc hay không.
- Có lưu intermediate JSON để resume/review không.

Tôi nghiêng mạnh về hướng:

- `page-level routing`
- `IR trung gian dạng JSON`
- `OCR động theo mode`
- `hybrid EPUB` làm mặc định cho tài liệu phức tạp
- `strict QA` trước khi đóng gói cuối


## Nút thắt lớn nhất

Ba nút thắt kỹ thuật khó nhất là:

- Suy ra reading order đúng trên layout nhiều cột hoặc nhiều box.[^2_15][^2_16]
- Dịch mà không làm gãy map giữa text, ảnh, caption và footnote.
- Duy trì cảm giác “đúng vị trí” của hình trong một định dạng reflow vốn không giữ toạ độ trang tuyệt đối.[^2_18][^2_17]

Bước nghiên cứu tiếp theo hợp lý nhất là đi sâu vào từng module: `PDF type detection`, `layout IR`, `OCR strategy matrix`, `image anchoring`, và `EPUB packaging details`. Bạn muốn tôi đào tiếp module nào trước?
<span style="display:none">[^2_29][^2_30][^2_31][^2_32][^2_33][^2_34][^2_35][^2_36][^2_37][^2_38][^2_39][^2_40][^2_41][^2_42][^2_43][^2_44][^2_45]</span>

<div align="center">⁂</div>

[^2_1]: https://artifex.com/blog/text-extraction-strategies-with-pymupdf

[^2_2]: https://w3c.github.io/epub-specs/archive/epub32/spec/epub-packages.html

[^2_3]: https://op.europa.eu/en/web/accessibility/transcript-introduction-to-accessible-epubs

[^2_4]: https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html

[^2_5]: https://abanoubhanna.com/posts/ocrmypdf/

[^2_6]: https://sourceforge.net/projects/ocrmypdf.mirror/

[^2_7]: https://pymupdf.readthedocs.io/en/latest/functions.html

[^2_8]: https://www.x-cmd.com/pkg/ocrmypdf/

[^2_9]: https://www.dynamsoft.com/codepool/deskew-scanned-document.html

[^2_10]: https://becominghuman.ai/how-to-automatically-deskew-straighten-a-text-image-using-opencv-a0c30aed83df

[^2_11]: https://github.com/pymupdf/PyMuPDF/issues/3122

[^2_12]: https://pyimagesearch.com/2021/11/15/tesseract-page-segmentation-modes-psms-explained-how-to-improve-your-ocr-accuracy/

[^2_13]: https://github.com/tesseract-ocr/tesseract/blob/main/doc/tesseract.1.asc

[^2_14]: https://stackoverflow.com/questions/77704558/how-to-do-only-page-segmentation-layout-detection-with-tesseract-mode-psm-2

[^2_15]: https://www.llamaindex.ai/blog/mastering-pdfs-extracting-sections-headings-paragraphs-and-tables-with-cutting-edge-parser-faea18870125

[^2_16]: https://arxiv.org/html/2410.09871v1

[^2_17]: https://idpf.org/epub/fxl/

[^2_18]: https://wiki.mobileread.com/wiki/Fixed_layout_ePub

[^2_19]: https://lapizdigi.wordpress.com/2016/05/28/fixed-layout-in-epub-3/

[^2_20]: https://github.com/aerkalov/ebooklib

[^2_21]: https://docs.sourcefabric.org/projects/ebooklib/en/latest/tutorial.html

[^2_22]: https://www.w3.org/publishing/epub32/epub-mediaoverlays.html

[^2_23]: https://idpf.org/epub/30/spec/epub30-mediaoverlays-20110215.html

[^2_24]: https://github.com/w3c/epub-specs/issues/1458

[^2_25]: https://www.kryonpublishing.com/blogs/epub-accessibility-guide-for-publishers

[^2_26]: https://www.w3.org/TR/epub-a11y-tech-12/

[^2_27]: https://pymupdf.readthedocs.io/en/latest/about.html

[^2_28]: https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html

[^2_29]: https://github.com/pymupdf/PyMuPDF-Utilities/blob/master/OCR/tesseract1.py

[^2_30]: http://www.3waysoft.com/3waysoft_document/html/GenAI/PyMuPDF.html

[^2_31]: https://stackoverflow.com/questions/78093872/i-am-building-code-to-extact-text-from-image-if-the-pdf-has-images-inside-it-py

[^2_32]: https://github.com/open-webui/open-webui/discussions/17621

[^2_33]: https://www.youtube.com/watch?v=tcse0XRa5oA

[^2_34]: https://www.w3.org/submissions/2017/SUBM-epub-mediaoverlays-20170125/

[^2_35]: https://daisy.org/info-help/guidance-training/standards/navigable-audio-only-epub3-guidelines/

[^2_36]: https://github.com/aerkalov/ebooklib/issues/194

[^2_37]: https://mixpeek.com/curated-lists/best-pdf-extraction-tools

[^2_38]: https://www.scribd.com/document/931128173/W3C-EPUB-3-3-2025

[^2_39]: https://stackoverflow.com/questions/75386058/python3-project-to-build-a-comic-epub-file-using-ebooklib

[^2_40]: https://github.com/readest/readest/issues/900

[^2_41]: https://www.kaggle.com/code/dhorvay/pytesseract-page-segmentation-modes-psms

[^2_42]: https://groups.google.com/g/tesseract-ocr/c/-EmLjGcmJI4

[^2_43]: https://stackoverflow.com/questions/78337034/deskew-image-using-opencv-in-python

[^2_44]: https://tesseract.patagames.com/help/html/T_Patagames_Ocr_Enums_PageSegMode.htm

[^2_45]: https://forum.opencv.org/t/opencv-python-preprocessing-strategies-for-ocr-pytesseract-character-recognition/19674


---

# đi sâu vào từng module.  Nêu rõ và hướng dẫn các phần mềm cần cài đặt

Để làm skill này **chuẩn kỹ thuật**, bạn nên tách nó thành 7 module rõ ràng, và mỗi module có phần mềm/phụ thuộc riêng. Bộ cài đặt cốt lõi gần như chắc chắn sẽ gồm Python 3, PyMuPDF, Tesseract OCR, OCRmyPDF, Ghostscript, pypdfium2, OpenCV và EbookLib; trong đó PyMuPDF dùng để phân tích/trích xuất, Tesseract + OCRmyPDF xử lý scan/OCR, pypdfium2 để render/đối chiếu, còn EbookLib để đóng gói EPUB 3.[^3_1][^3_2][^3_3][^3_4][^3_5]

## Phần mềm cần cài

PyMuPDF có OCR tích hợp nhưng phụ thuộc vào Tesseract cài riêng, nên chỉ `pip install pymupdf` là chưa đủ để OCR chạy được.[^3_1]
OCRmyPDF cũng không phải thư viện Python thuần; tài liệu cài đặt của nó cho thấy trên Linux có thể cài trực tiếp bằng package manager, còn thực tế vận hành thường đi kèm Ghostscript và các language pack của Tesseract.[^3_2][^3_6][^3_7]

Bộ cài đặt nên có:

- Python 3.10+ để chạy pipeline Python, cùng `venv` để cô lập môi trường.[^3_8][^3_5]
- Tesseract OCR, vì PyMuPDF OCR hiện dựa trên Tesseract và Tesseract là engine chính cho OCR trang scan.[^3_9][^3_1]
- Language packs cho Tesseract, tối thiểu `eng`, và nếu muốn OCR tiếng Việt hoặc tài liệu đa ngôn ngữ thì thêm `vie` cùng các gói ngôn ngữ khác.[^3_10][^3_11]
- OCRmyPDF để tạo searchable PDF, đặc biệt hữu ích cho PDF scan và mixed PDF.[^3_6][^3_12]
- Ghostscript, vì đây là dependency thường gặp trong hệ OCR/PDF toolchain và OCRmyPDF ecosystem.[^3_4][^3_7]
- PyMuPDF để detect page type, trích text, block, image, bbox, font/style info.[^3_9][^3_1]
- pypdfium2 để render trang PDF ra bitmap nhanh và ổn định cho OCR preprocessing hoặc so khớp bố cục.[^3_5]
- OpenCV để deskew, threshold, denoise và tiền xử lý ảnh trước OCR.[^3_13][^3_14]
- EbookLib để dựng EPUB 3, nav, spine, images, cover và chapter XHTML.[^3_3][^3_15]

Lệnh cài Python packages ở mức tối thiểu nên là:

- `pip install pymupdf pypdfium2 opencv-python pillow ebooklib`
- `pip install ocrmypdf` nếu môi trường đã có dependency hệ thống phù hợp.[^3_6][^3_3][^3_5]

Nếu bạn dùng Ubuntu/Debian, bước hệ thống thường sẽ gần với:

- `sudo apt-get install tesseract-ocr`
- `sudo apt-get install tesseract-ocr-vie tesseract-ocr-eng`
- `sudo apt-get install ocrmypdf`
- `sudo apt-get install ghostscript`[^3_7][^3_2]

Trên macOS, Ghostscript có thể cài bằng Homebrew hoặc MacPorts theo tài liệu chính thức của Ghostscript.[^3_4]
Trên Windows, Ghostscript dùng installer riêng, và tài liệu Ghostscript nêu rõ cài bằng executable installer là cách chuẩn.[^3_4]

## Module 1: PDF type detection

Đây là module quyết định trang nào đi native extraction, trang nào đi OCR, và trang nào cần hybrid fallback. Artifex khuyến nghị phân tích theo từng trang để chỉ OCR những trang thực sự cần, giúp tiết kiệm thời gian xử lý.[^3_9]

### Mục tiêu

- Xác định PDF có text layer hay không.
- Phát hiện mixed PDF.
- Tính độ phức tạp layout.
- Gán route xử lý cho từng trang.


### Input

- File PDF gốc.


### Output

- `document_profile.json`
- `page_routes.json`


### Kỹ thuật

Dùng PyMuPDF để lấy:

- `page.get_text()` hoặc textpage.
- Số block text.
- Số ảnh, diện tích ảnh.
- Font/span count nếu có.
- Metadata trang như rotation.[^3_16][^3_1]

Heuristic nên có:

- `native_text_chars`
- `image_area_ratio`
- `text_block_count`
- `suspected_scan = native_text_chars < threshold && image_area_ratio > threshold`
- `layout_complexity_score`


### Kết quả route

- `native`
- `ocr`
- `hybrid`
- `fixed-layout-candidate`


### Phần mềm cần cài

- PyMuPDF.[^3_8]


## Module 2: Normalize và preprocessing

Module này làm sạch đầu vào trước khi OCR hoặc parse sâu hơn. Tesseract documentation nhấn mạnh OCR tốt hơn nhiều nếu ảnh đạt khoảng 300 DPI và được xử lý rescale, binarisation, noise removal, deskew đúng cách.[^3_17]

### Mục tiêu

- Sửa xoay/lệch.
- Chuẩn hoá DPI.
- Bỏ nhiễu nền.
- Chuẩn bị ảnh OCR-friendly.


### Input

- Trang PDF render ra ảnh hoặc image-only page.


### Output

- Ảnh trang đã clean.
- Log preprocessing.


### Kỹ thuật

Dùng pypdfium2 hoặc PyMuPDF để render trang thành bitmap ở 300 DPI, vì đây là mức được Tesseract khuyến nghị cho chất lượng OCR tốt.[^3_17][^3_5]
Sau đó dùng OpenCV:

- grayscale
- gaussian blur
- Otsu threshold
- morphology
- deskew bằng contour/minAreaRect hoặc line-based method.[^3_14][^3_13]


### Vì sao cần riêng module này

Nếu bạn OCR trực tiếp từ scan lệch góc, nền xám, hoặc trang mờ, sai số sẽ kéo theo lỗi dịch và lỗi EPUB về sau. Tesseract docs nhấn mạnh các yếu tố như binarisation, noise removal, deskewing và segmentation method đều ảnh hưởng mạnh đến chất lượng.[^3_17]

### Phần mềm cần cài

- pypdfium2.[^3_5]
- OpenCV (`opencv-python`).[^3_13]
- Pillow cho một số thao tác ảnh.[^3_18]


## Module 3: OCR engine orchestration

Đây là module điều phối giữa PyMuPDF OCR, Tesseract trực tiếp và OCRmyPDF. PyMuPDF xác nhận OCR dựa trên Tesseract, nhưng với tài liệu scan hoặc mixed PDF, OCRmyPDF thường phù hợp hơn để tạo searchable PDF trước.[^3_12][^3_1]

### Mục tiêu

- Chọn engine OCR phù hợp.
- Chọn ngôn ngữ OCR.
- Chọn PSM phù hợp từng loại trang.
- Sinh searchable text layer.


### Nhánh kỹ thuật

1. **OCRmyPDF path**
Dùng khi muốn giữ PDF sau OCR để parse lại bằng PyMuPDF. Đây là đường tốt cho scan book và mixed PDFs.[^3_12][^3_6]
2. **PyMuPDF OCR path**
Dùng khi chỉ cần OCR chọn lọc vài trang hoặc OCR-in-memory ở bước parse.[^3_1][^3_9]
3. **Tesseract direct path**
Dùng cho vùng crop, figure caption, sparse text, biểu mẫu hoặc khi cần tinh chỉnh sâu `--psm`, whitelist, dictionary behavior.[^3_19][^3_17]

### Chọn PSM

Tesseract docs nêu rõ các Page Segmentation Modes từ 0 đến 13, với các mode khác nhau cho auto layout, single block, single line và sparse text.[^3_17]

Gợi ý matrix:

- `psm 3`: mặc định cho trang văn bản thường.[^3_17]
- `psm 4`: một cột, kích cỡ chữ thay đổi.[^3_17]
- `psm 6`: một block chữ đồng nhất.[^3_17]
- `psm 11`: sparse text, text rải rác.[^3_17]
- `psm 12`: sparse text + orientation/script detection.[^3_17]
- `psm 7/13`: line OCR cho caption crop hoặc footnote crop.[^3_17]

Điểm đáng chú ý là có case PyMuPDF OCR cho kết quả thiếu text hơn Tesseract direct với `--psm 11`, nên skill nên cho phép retry OCR theo mode khác khi coverage thấp.[^3_20]

### Tinh chỉnh OCR

Tesseract docs cũng nêu có thể:

- tắt dictionaries bằng `load_system_dawg=false` và `load_freq_dawg=false`
- dùng `tessedit_char_whitelist`
- thêm word lists/patterns khi domain cụ thể.[^3_17]

Điều này rất hữu ích cho:

- sách có nhiều mã số
- toán học
- sách kỹ thuật
- danh mục sản phẩm


### Phần mềm cần cài

- Tesseract OCR engine.[^3_1]
- Tesseract language packs.[^3_11]
- OCRmyPDF.[^3_6]
- Ghostscript.[^3_7][^3_4]


## Module 4: Layout parsing và IR

Module này là lõi của toàn hệ thống, vì EPUB đẹp phụ thuộc vào việc bạn hiểu đúng bố cục logic của PDF. Các phân tích về PDF parsing hiện đại nhấn mạnh việc trích được section, heading, paragraph, tables thay vì chỉ text tuần tự.[^3_21][^3_22]

### Mục tiêu

- Biến PDF thành intermediate representation có cấu trúc.
- Bảo toàn reading order.
- Gắn text, bbox, style, image, caption, footnote.


### Input

- PDF native hoặc PDF sau OCR.


### Output

- `document_ir.json`


### Cấu trúc IR đề xuất

- `Document`
- `Page`
- `Block`
- `Line`
- `Span`
- `Figure`
- `Caption`
- `Table`
- `Footnote`
- `HeaderFooter`

Mỗi node nên có:

- `id`
- `page_no`
- `bbox`
- `order`
- `type`
- `text`
- `lang`
- `ocr_confidence`
- `style` như font size, bold, italic, alignment
- `asset_ref` nếu là ảnh


### Kỹ thuật

PyMuPDF để lấy text blocks, images, page geometry và text extraction structures.[^3_16][^3_9]
pypdfium2 có thể được dùng để render đối chiếu, ví dụ khi muốn crop đúng vùng figure/caption hoặc tạo ảnh fallback cho fixed-layout pages.[^3_5]

### Bài toán khó

- Nhiều cột.
- Header/footer lặp.
- Side note.
- Caption không nằm ngay dưới ảnh.
- Footnote cuối trang.
- Bảng bị OCR vỡ.

Vì vậy module này cần rule engine riêng cho reading order, không thể chỉ tin tuyệt đối vào thứ tự block thô từ PDF parser.

### Phần mềm cần cài

- PyMuPDF.[^3_9]
- pypdfium2.[^3_5]


## Module 5: Semantic classification

Sau khi có layout IR, bạn cần suy luận ngữ nghĩa để ra HTML/EPUB tử tế. W3C accessibility techniques nhấn mạnh heading phải mô tả đúng nội dung và cấu trúc heading nên nhất quán trong từng content document.[^3_23]

### Mục tiêu

- Phân loại `h1/h2/h3/p/list/caption/blockquote/footnote/table`.
- Loại bỏ header/footer.
- Phân chương/mục hợp lý.


### Input

- `document_ir.json`


### Output

- `semantic_ir.json`


### Heuristic chính

- Cỡ chữ tương đối toàn sách.
- Bold/italic/small caps.
- Khoảng cách trước/sau.
- Căn giữa/căn trái.
- Pattern đánh số như `Chương 1`, `1.2`, `I.`, `A.`.
- Vị trí cuối trang cho footnote.
- Block ngay sau figure có font nhỏ hơn thì thường là caption.


### Quy tắc quan trọng

Nếu tách nhiều chapter XHTML, mỗi file nên có title mô tả rõ nội dung, vì nếu thiếu title thì assistive technologies có thể đọc tên file thay thế.[^3_23]
Heading trong một content document nên có trật tự hợp lý, không nên mở file bằng `h3` rồi sau đó mới xuất hiện `h1` hoặc `h2`.[^3_23]

### Phần mềm cần cài

- Không cần software hệ thống mới; chủ yếu là rule engine trong Python dựa trên output từ PyMuPDF.[^3_23]


## Module 6: Translation và text QA

Dịch là module độc lập, không nên trộn vào parse. Translation phải dựa trên semantic block đã ổn định để tránh làm vỡ liên kết giữa text và layout.

### Mục tiêu

- Dịch sang tiếng Việt theo block.
- Bảo toàn cấu trúc.
- Kiểm soát lỗi do OCR.


### Input

- `semantic_ir.json`


### Output

- `translated_ir.json`


### Cách làm đúng

Mỗi block cần giữ:

- `source_text`
- `translated_text`
- `source_lang`
- `confidence`
- `review_flags`


### Rule quan trọng

- Heading dịch riêng.
- Caption dịch riêng nhưng giữ gắn với figure.
- Footnote giữ anchor ID cũ.
- Danh sách bullet không được mất marker.
- Số trang, số tham chiếu, công thức, code, URL phải được bảo toàn.


### QA nên có

- Chênh lệch độ dài quá lớn.
- Mất số tham chiếu.
- Mất dấu ngoặc/cặp quote.
- OCR confidence thấp nhưng đã dịch tự động.
- Tên riêng/thuật ngữ bị Việt hoá sai.


### Phần mềm cần cài

- Tuỳ engine dịch bạn sẽ chọn sau; về module nội bộ thì chưa cần phần mềm cố định ở giai đoạn nghiên cứu.


## Module 7: EPUB composition

Đây là nơi biến IR thành ebook thật sự. EPUB Packages 3.2 quy định Navigation Document là thành phần bắt buộc của EPUB Package, và Navigation Document cũng phải được đưa vào spine.[^3_24][^3_25]

### Mục tiêu

- Tạo EPUB 3 hợp lệ.
- Có TOC, spine, nav, cover, CSS, images, chapters.
- Đọc ổn trên e-reader.


### Input

- `translated_ir.json`
- `assets/`


### Output

- `book.epub`


### Kỹ thuật

EbookLib cho phép:

- tạo `EpubBook`
- thêm item HTML/CSS/image
- set cover
- add nav và ncx
- ghi file EPUB.[^3_3][^3_18]


### Các thành phần bắt buộc

- Manifest.
- Spine.
- Navigation Document.[^3_25][^3_24]


### Chi tiết quan trọng

Thứ tự mục trong `toc nav` phải phản ánh đúng thứ tự spine và thứ tự target trong từng content document.[^3_26]
Các chapter HTML nên có title mô tả đúng nội dung cho accessibility.[^3_23]
Nếu có link trong Navigation Document đến một content resource thì resource đó phải nằm trong spine.[^3_24]

### Ảnh

EbookLib cho phép thêm ảnh như `EpubItem` và tham chiếu qua `src` trong XHTML.[^3_18][^3_3]
Cover có thể set riêng bằng `set_cover()`.[^3_18]

### Fixed-layout / hybrid

Nếu cần giữ nguyên bố cục trang phức tạp, EPUB 3 fixed layout là hướng phù hợp hơn reflow hoàn toàn.[^3_27][^3_28]
Hybrid strategy hợp lý là:

- chương text thường: XHTML reflow
- vài trang đặc biệt: fixed-layout page hoặc full-page image section


### Phần mềm cần cài

- EbookLib.[^3_15][^3_3]


## Module 8: Accessibility và validation

Nếu bạn muốn đầu ra “chuẩn chỉnh”, thì accessibility phải được build từ đầu chứ không vá sau. W3C EPUB Accessibility Techniques nhấn mạnh title cho content documents, heading rõ ràng, và cấu trúc có ý nghĩa.[^3_23]

### Mục tiêu

- EPUB dễ dùng với screen reader.
- Hình có alt hợp lý.
- Nav và heading đúng.
- Reading order logic.


### Việc cần làm

- Mỗi XHTML có `<title>` mô tả rõ.[^3_23]
- Heading đúng cấp và đúng nội dung.[^3_23]
- Figure có `alt`; nếu có caption thì tận dụng caption để sinh alt rút gọn.[^3_23]
- Cover, toc, bodymatter nên được tổ chức rõ trong package/navigation.[^3_29]


### Phần mềm nên có thêm

Nếu đi xa hơn nghiên cứu hiện tại, bạn sẽ muốn thêm EPUB validator chuyên dụng; tuy nhiên trong các nguồn hiện tại ta đã xác nhận được yêu cầu spec-level về nav/spine/accessibility, nên ở bước thiết kế module bạn có thể xây validation nội bộ trước.[^3_24][^3_23]

## Cấu hình cài đặt đề xuất

### Ubuntu/Debian

- `sudo apt-get update`
- `sudo apt-get install python3 python3-venv python3-pip`
- `sudo apt-get install tesseract-ocr tesseract-ocr-eng tesseract-ocr-vie`
- `sudo apt-get install ocrmypdf`
- `sudo apt-get install ghostscript`
- `python3 -m venv .venv`
- `source .venv/bin/activate`
- `pip install pymupdf pypdfium2 opencv-python pillow ebooklib`[^3_2][^3_3][^3_7][^3_5]


### macOS

- Cài Python 3.
- Cài Tesseract.
- Cài language packs tương ứng.
- Cài Ghostscript bằng Homebrew/MacPorts như tài liệu Ghostscript gợi ý.[^3_4]
- Tạo venv rồi `pip install pymupdf pypdfium2 opencv-python pillow ebooklib ocrmypdf` nếu dependency đã ổn.[^3_6][^3_5]


### Windows

- Cài Python 3.
- Cài Tesseract OCR bằng installer và nhớ kiểm tra PATH.
- Cài Ghostscript bằng installer chính thức.[^3_4]
- Tạo virtual environment.
- Cài các Python package bằng pip.[^3_3][^3_5]


## Thứ tự cài đặt nên làm

Tôi khuyên cài theo thứ tự này để ít lỗi nhất:

1. Python 3 + `venv`.[^3_8]
2. Tesseract OCR + language packs.[^3_11][^3_1]
3. Ghostscript.[^3_7][^3_4]
4. OCRmyPDF và test `ocrmypdf --version`.[^3_6]
5. Python libs: PyMuPDF, pypdfium2, OpenCV, Pillow, EbookLib.[^3_3][^3_5]
6. Test nhanh:

- PyMuPDF mở được PDF.
- Tesseract OCR được một ảnh.
- OCRmyPDF tạo được searchable PDF.
- pypdfium2 render được một trang.
- EbookLib tạo được EPUB tối thiểu.[^3_1][^3_3][^3_5][^3_6]


## Khuyến nghị thực tế

Nếu mục tiêu là skill production-grade, môi trường tốt nhất là Linux hoặc WSL trên Windows, vì OCRmyPDF và toolchain PDF/OCR thường ổn định hơn trong môi trường Unix-like theo hướng dẫn cài đặt của chính OCRmyPDF.[^3_2]
Ngoài ra, bạn nên giữ thiết kế sao cho mỗi module chạy độc lập được bằng CLI nội bộ, ví dụ `detect`, `ocr`, `parse`, `translate`, `compose`, `validate`, vì cách đó giúp debug tài liệu lỗi dễ hơn nhiều so với một pipeline “all-in-one”.

Tiếp theo tôi có thể đi sâu hơn từng module ở mức **thuật toán + pseudo-code + cấu trúc thư mục dự án**, bắt đầu từ `PDF type detection` rồi xuống `OCR strategy matrix`.
<span style="display:none">[^3_30][^3_31][^3_32][^3_33][^3_34][^3_35][^3_36][^3_37][^3_38][^3_39][^3_40][^3_41][^3_42][^3_43][^3_44][^3_45][^3_46][^3_47][^3_48][^3_49][^3_50][^3_51][^3_52]</span>

<div align="center">⁂</div>

[^3_1]: https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html

[^3_2]: https://ocrmypdf.readthedocs.io/en/v11.6.0/installation.html

[^3_3]: https://docs.sourcefabric.org/projects/ebooklib/en/latest/tutorial.html

[^3_4]: https://ghostscript.readthedocs.io/en/latest/Install.html

[^3_5]: https://pypi.org/project/pypdfium2/3.5.0/

[^3_6]: https://ocrmypdf.readthedocs.io/en/latest/installation.html

[^3_7]: https://ghostscript.com/faq

[^3_8]: https://pymupdf.readthedocs.io/en/latest/the-basics.html

[^3_9]: https://artifex.com/blog/text-extraction-strategies-with-pymupdf

[^3_10]: https://www.nutrient.io/blog/extract-text-from-pdf-pymupdf/

[^3_11]: https://ocrmypdf.readthedocs.io

[^3_12]: https://abanoubhanna.com/posts/ocrmypdf/

[^3_13]: https://www.dynamsoft.com/codepool/deskew-scanned-document.html

[^3_14]: https://stackoverflow.com/questions/78337034/deskew-image-using-opencv-in-python

[^3_15]: https://pypi.org/project/EbookLib/

[^3_16]: https://pymupdf.readthedocs.io/en/latest/page.html

[^3_17]: https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html

[^3_18]: https://github.com/aerkalov/ebooklib/issues/194

[^3_19]: https://github.com/tesseract-ocr/tesseract/blob/main/doc/tesseract.1.asc

[^3_20]: https://github.com/pymupdf/PyMuPDF/issues/3122

[^3_21]: https://www.llamaindex.ai/blog/mastering-pdfs-extracting-sections-headings-paragraphs-and-tables-with-cutting-edge-parser-faea18870125

[^3_22]: https://arxiv.org/html/2410.09871v1

[^3_23]: https://www.w3.org/TR/epub-a11y-tech-12/

[^3_24]: https://www.w3.org/publishing/epub32/epub-packages.html

[^3_25]: https://www.w3.org/publishing/epub32/epub-spec.html

[^3_26]: https://github.com/w3c/epub-specs/issues/1283

[^3_27]: https://idpf.org/epub/fxl/

[^3_28]: https://wiki.mobileread.com/wiki/Fixed_layout_ePub

[^3_29]: https://format.mtm.se/nordic_epub/2020-1/

[^3_30]: https://pymupdf.readthedocs.io

[^3_31]: https://github.com/pymupdf/pymupdf

[^3_32]: https://wiki.logicaldoc.com/wiki/Upgrade_Tesseract_OCR

[^3_33]: https://pymupdf.readthedocs.io/en/latest/pymupdf4llm/

[^3_34]: https://ocrmypdf.readthedocs.io/en/v8.2.2/installation.html

[^3_35]: https://groups.google.com/g/tesseract-ocr/c/NNk6W2ez9Ys

[^3_36]: https://www.reddit.com/r/learnpython/comments/mdfyzw/trying_to_get_images_out_of_ebooks_with_ebooklib/

[^3_37]: https://stackoverflow.com/questions/33433223/reading-images-into-ebooklib-epub-in-python-3-4

[^3_38]: https://stackoverflow.com/questions/78991208/how-to-generate-minimal-epub-file-using-ebooklib

[^3_39]: https://4each.com.br/threads/python-how-to-generate-minimal-epub-file-using-ebooklib.50923/

[^3_40]: https://w3c.github.io/epub-specs/epub34/a11y/

[^3_41]: https://idpf.org/epub/a11y/techniques/

[^3_42]: https://github.com/aerkalov/ebooklib/issues/129

[^3_43]: https://ghostscript.com

[^3_44]: http://web.mit.edu/ghostscript/src/ghostscript-8.14/doc/Install.htm

[^3_45]: https://ghostscript.readthedocs.io/en/latest/Make.html

[^3_46]: https://www.scribd.com/document/131554047/Ghostscript-Black-Box-Magic

[^3_47]: https://docs.opencv.org/4.x/dd/d3b/tutorial_py_svm_opencv.html

[^3_48]: https://pypi.org/project/pypdfium2/2.7.2/

[^3_49]: https://www.ghostscript.com/releases/gsdnld.html

[^3_50]: https://pypi.org/project/pypdfium2/0.7.0/

[^3_51]: https://github.com/Alfresco/docs-alfresco/blob/master/_archive/content-services/5.2/concepts/install-GhostScript.md

[^3_52]: https://pypi.org/project/pypdfium2/1.3.0/


---

# đi sâu hơn từng module ở mức thuật toán + pseudo-code + cấu trúc thư mục dự án

Được, giờ nên chuyển từ mức “kiến trúc” sang mức **thiết kế triển khai**. Tôi sẽ đi theo 3 lớp cho từng module: thuật toán, pseudo-code, và cấu trúc thư mục để sau này bạn có thể biến thành skill hoặc project Python thật.[^4_1][^4_2][^4_3]

## Cấu trúc dự án

Tôi khuyên tách dự án thành pipeline nhiều stage, mỗi stage ghi artifact JSON/PDF/EPUB riêng để dễ debug. Cách này rất hợp với thực tế OCRmyPDF có thể chỉ OCR những trang không có text bằng `--skip-text`, còn PyMuPDF lại phù hợp cho bước parse có toạ độ block và span.[^4_4][^4_2][^4_3]

```text
pdf2epub_skill/
├─ pyproject.toml
├─ README.md
├─ .env.example
├─ configs/
│  ├─ default.yaml
│  ├─ ocr.yaml
│  ├─ translate.yaml
│  └─ epub.yaml
├─ scripts/
│  ├─ run_pipeline.py
│  ├─ detect_only.py
│  ├─ ocr_only.py
│  ├─ parse_only.py
│  ├─ compose_only.py
│  └─ validate_epub.py
├─ src/
│  └─ pdf2epub/
│     ├─ __init__.py
│     ├─ cli.py
│     ├─ models/
│     │  ├─ document.py
│     │  ├─ page.py
│     │  ├─ block.py
│     │  └─ asset.py
│     ├─ stages/
│     │  ├─ detect.py
│     │  ├─ normalize.py
│     │  ├─ ocr.py
│     │  ├─ parse.py
│     │  ├─ semantics.py
│     │  ├─ translate.py
│     │  ├─ compose_epub.py
│     │  └─ validate.py
│     ├─ engines/
│     │  ├─ pymupdf_engine.py
│     │  ├─ pdfium_engine.py
│     │  ├─ tesseract_engine.py
│     │  ├─ ocrmypdf_engine.py
│     │  └─ ebooklib_engine.py
│     ├─ heuristics/
│     │  ├─ routing.py
│     │  ├─ reading_order.py
│     │  ├─ heading_rules.py
│     │  ├─ caption_rules.py
│     │  └─ footer_header_rules.py
│     ├─ utils/
│     │  ├─ io.py
│     │  ├─ image.py
│     │  ├─ lang.py
│     │  ├─ hashes.py
│     │  └─ logging.py
│     └─ prompts/
│        ├─ translate_block.txt
│        └─ repair_semantics.txt
├─ data/
│  ├─ input/
│  ├─ work/
│  │  ├─ 01_detect/
│  │  ├─ 02_normalize/
│  │  ├─ 03_ocr/
│  │  ├─ 04_parse/
│  │  ├─ 05_semantics/
│  │  ├─ 06_translate/
│  │  ├─ 07_epub/
│  │  └─ 08_validate/
│  └─ output/
│     ├─ final.epub
│     ├─ qa_report.json
│     └─ page_map.json
└─ tests/
   ├─ test_detect.py
   ├─ test_ocr.py
   ├─ test_parse.py
   ├─ test_semantics.py
   └─ test_compose.py
```

Cấu trúc này phản ánh đúng chuỗi công việc thực tế: detect → OCR/normalize → parse → semantic → compose → validate, thay vì một script monolithic rất khó kiểm soát.[^4_5][^4_1]

## Module 1: Detect

Mục tiêu của module này là route từng trang sang `native`, `ocr`, `hybrid`, hoặc `fixed-layout-candidate`. PyMuPDF hỗ trợ lấy text dạng blocks và dict với thông tin vị trí, nên nó rất hợp để đo “mật độ text thật” và khả năng tái dựng reading order.[^4_2][^4_3]

### Thuật toán

1. Mở PDF bằng PyMuPDF.
2. Với mỗi trang:

- lấy plain text và `get_text("blocks")`
- lấy `get_text("dict")` để đếm spans/fonts
- lấy danh sách image objects
- tính diện tích trang và diện tích ảnh

3. Tính các chỉ số:

- `native_char_count`
- `text_block_count`
- `avg_chars_per_block`
- `image_area_ratio`
- `font_span_count`
- `layout_fragmentation_score`

4. Áp heuristic route:

- text gần như rỗng + ảnh lớn → `ocr`
- text tốt + block ít nhiễu → `native`
- text có nhưng layout phức tạp/ảnh dày → `hybrid`
- nhiều vùng không tuyến tính → `fixed-layout-candidate`


### Pseudo-code

```python
def detect_document(pdf_path):
    doc = fitz.open(pdf_path)
    result = {"pages": [], "doc_flags": {}}

    for page_no, page in enumerate(doc):
        text = page.get_text("text")
        blocks = page.get_text("blocks")
        d = page.get_text("dict")
        images = page.get_images(full=True)

        page_area = page.rect.width * page.rect.height
        image_area = estimate_total_image_area(page, images)

        native_char_count = len(text.strip())
        text_block_count = len([b for b in blocks if b[^4_6] == 0])
        font_span_count = count_spans(d)
        image_area_ratio = image_area / max(page_area, 1)
        frag_score = fragmentation_score(blocks, d)

        route = classify_page(
            native_char_count=native_char_count,
            text_block_count=text_block_count,
            image_area_ratio=image_area_ratio,
            font_span_count=font_span_count,
            frag_score=frag_score
        )

        result["pages"].append({
            "page_no": page_no,
            "route": route,
            "native_char_count": native_char_count,
            "text_block_count": text_block_count,
            "image_area_ratio": image_area_ratio,
            "font_span_count": font_span_count,
            "frag_score": frag_score
        })

    result["doc_flags"] = summarize_routes(result["pages"])
    return result
```


### Ghi chú thiết kế

`Page.get_text("blocks")` trả ra bbox và text block, rất hữu ích để suy reading order sơ bộ.[^4_2]
`Page.get_text("dict")` cho line/span cùng style information, nên bạn nên dùng cả hai: `blocks` để route nhanh, `dict` để phân tích sâu hơn.[^4_3]

## Module 2: Normalize

Module này chỉ áp cho trang route sang OCR hoặc hybrid. Tesseract docs nhấn mạnh OCR tốt hơn nếu ảnh được rescale hợp lý, deskew, và xử lý nhiễu trước khi nhận dạng.[^4_6]

### Thuật toán

1. Render trang PDF sang ảnh 300 DPI.
2. Convert grayscale.
3. Ước lượng góc nghiêng.
4. Deskew.
5. Binarize bằng Otsu hoặc adaptive threshold.
6. Denoise nhẹ.
7. Với trang nền xấu, tạo thêm một bản preprocessing thay thế.
8. Lưu nhiều phiên bản nếu muốn OCR retry theo quality profile.

### Pseudo-code

```python
def normalize_page(pdf_path, page_no, dpi=300):
    img = render_page_to_image(pdf_path, page_no, dpi=dpi)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    angle = estimate_skew_angle(gray)
    deskewed = rotate_image(gray, -angle)

    bin_otsu = cv2.threshold(
        deskewed, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )[^4_1]

    denoised = cv2.medianBlur(bin_otsu, 3)

    variants = {
        "gray": gray,
        "deskewed": deskewed,
        "bin_otsu": bin_otsu,
        "denoised": denoised
    }

    best = select_best_variant_for_ocr(variants)
    return {
        "page_no": page_no,
        "skew_angle": angle,
        "variant_paths": save_variants(variants),
        "selected_variant": save_image(best)
    }
```


### Ghi chú thiết kế

Tesseract khuyến nghị khoảng 300 DPI và nhấn mạnh binarisation, deskewing, border/noise handling là các biến số lớn.[^4_6]
Module này nên độc lập để bạn có thể benchmark từng kiểu preprocessing cho từng loại sách khác nhau.

## Module 3: OCR orchestration

Module này điều phối OCRmyPDF, PyMuPDF OCR, và Tesseract direct. OCRmyPDF có `--skip-text`, nghĩa là với mixed PDF bạn có thể OCR lại cả file nhưng tự động bỏ qua trang đã có text.[^4_7][^4_4]

### Thuật toán tổng

1. Nếu file có nhiều trang OCR cần xử lý → ưu tiên OCRmyPDF toàn file với `--skip-text`.
2. Nếu chỉ vài trang cần OCR chọn lọc → render trang rồi dùng Tesseract/PyMuPDF OCR.
3. Nếu OCR coverage thấp hoặc layout rời rạc → retry bằng PSM khác.
4. Ghi confidence và text coverage.

### Pseudo-code

```python
def ocr_document(pdf_path, detect_result, cfg):
    ocr_pages = [p for p in detect_result["pages"] if p["route"] in ("ocr", "hybrid")]

    if should_run_ocrmypdf(ocr_pages, total_pages=len(detect_result["pages"])):
        out_pdf = run_ocrmypdf(
            input_pdf=pdf_path,
            output_pdf=cfg.ocr_output_pdf,
            skip_text=True,
            languages=cfg.langs,
            optimize=1
        )
        return {"mode": "ocrmypdf", "ocr_pdf": out_pdf}

    page_outputs = []
    for page in ocr_pages:
        norm = normalize_page(pdf_path, page["page_no"])
        text1 = run_tesseract(norm["selected_variant"], psm=3, langs=cfg.langs)
        cov1 = estimate_text_coverage(text1)

        if cov1 < cfg.min_coverage:
            text2 = run_tesseract(norm["selected_variant"], psm=11, langs=cfg.langs)
            chosen = pick_best_ocr([text1, text2])
        else:
            chosen = text1

        page_outputs.append({
            "page_no": page["page_no"],
            "ocr_text": chosen["text"],
            "ocr_confidence": chosen["confidence"],
            "psm_used": chosen["psm"]
        })

    return {"mode": "page_ocr", "pages": page_outputs}
```


### Decision matrix

- Sách scan nguyên cuốn → OCRmyPDF trước.[^4_8]
- Mixed PDF → OCRmyPDF `--skip-text`.[^4_4]
- Figure caption nhỏ, text rời rạc → Tesseract direct với `psm 11` hoặc line-based mode.[^4_6]
- PDF có thể parse native nhưng vài vùng ảnh chứa text → OCR cục bộ vùng crop.


### Ghi chú thiết kế

Bạn nên giữ raw OCR text riêng, không trộn thẳng vào parse output, để sau này có thể audit khi OCR sinh ra “garbage Unicode”, một tình huống đã được báo cáo trong OCRmyPDF issue thực tế.[^4_9]

## Module 4: Parse

Đây là lõi parse layout. PyMuPDF docs mô tả `get_text("blocks")` cho block-level bbox và `get_text("dict")` cho line/span/style, nên module này phải sinh ra IR đủ giàu để các bước sau dùng được.[^4_3][^4_2]

### Thuật toán

1. Chọn nguồn text cho từng trang:

- native text nếu route `native`
- OCR PDF hoặc OCR output nếu route `ocr`
- mixed merge nếu route `hybrid`

2. Lấy block-level structure.
3. Chuẩn hoá block.
4. Tách line, span, style.
5. Phát hiện image anchors.
6. Tạo IR cho page.

### Data model tối thiểu

```python
@dataclass
class Span:
    text: str
    bbox: tuple
    font: str
    size: float
    flags: int
    color: tuple | None
    source: str  # native | ocr

@dataclass
class Block:
    id: str
    page_no: int
    bbox: tuple
    block_type: str  # text | image | table | unknown
    lines: list
    reading_order: int | None = None

@dataclass
class Figure:
    id: str
    page_no: int
    bbox: tuple
    image_path: str
    caption_block_id: str | None = None
```


### Pseudo-code

```python
def parse_page(doc, page_no, source_mode):
    page = doc[page_no]
    raw = page.get_text("dict")
    blocks = []

    for b in raw["blocks"]:
        if b["type"] == 0:
            block = parse_text_block(b, page_no, source_mode)
        elif b["type"] == 1:
            block = parse_image_block(b, page_no)
        else:
            block = parse_unknown_block(b, page_no)
        blocks.append(block)

    blocks = assign_reading_order(blocks)
    figures = link_figures(blocks)
    headers, footers = detect_header_footer_candidates(blocks)

    return {
        "page_no": page_no,
        "width": page.rect.width,
        "height": page.rect.height,
        "blocks": blocks,
        "figures": figures,
        "header_candidates": headers,
        "footer_candidates": footers
    }
```


### Reading order heuristic

1. Chia block theo cột dựa trên `x0/x1`.
2. Sắp trong từng cột theo `y0`.
3. Nối cột trái → phải.
4. Riêng caption có thể “hút” về image gần nhất theo khoảng cách hình học.
5. Header/footer lặp lại nhiều trang thì đánh cờ loại trừ.

### Pseudo-code reading order

```python
def assign_reading_order(blocks):
    text_blocks = [b for b in blocks if b.block_type == "text"]
    columns = cluster_by_x_projection(text_blocks)

    ordered = []
    for col in sort_columns_left_to_right(columns):
        ordered.extend(sorted(col, key=lambda b: (b.bbox[^4_1], b.bbox[^4_0])))

    for i, block in enumerate(ordered):
        block.reading_order = i

    return merge_non_text_blocks(blocks, ordered)
```


## Module 5: Semantics

EPUB accessibility guidance yêu cầu heading và title rõ ràng, nên module semantics phải nâng layout IR thành semantic IR.[^4_10]

### Thuật toán

1. Tính thống kê font cho toàn document:

- median font size
- top recurring font sizes
- bold ratio

2. Chấm điểm cho từng block:

- heading score
- caption score
- footer/header score
- footnote score

3. Gán nhãn block.
4. Gom block thành chapter.
5. Xây toc candidates.

### Heuristic heading score

```text
heading_score =
  + font_size_zscore
  + bold_bonus
  + centered_bonus
  + whitespace_before_bonus
  - punctuation_penalty
  - too_long_penalty
```


### Pseudo-code

```python
def classify_semantics(document_ir):
    font_stats = compute_font_stats(document_ir)

    for page in document_ir["pages"]:
        for block in page["blocks"]:
            feats = extract_semantic_features(block, font_stats, page)
            scores = {
                "heading": score_heading(feats),
                "caption": score_caption(feats, page),
                "footnote": score_footnote(feats, page),
                "header_footer": score_header_footer(feats, document_ir),
                "paragraph": score_paragraph(feats),
                "list_item": score_list_item(feats)
            }
            block.semantic_type = argmax(scores)
            block.semantic_scores = scores

    chapters = segment_chapters(document_ir)
    toc = build_toc(chapters)
    return {"pages": document_ir["pages"], "chapters": chapters, "toc": toc}
```


### Chapter segmentation

- Heading cấp cao mở chapter mới.
- Trang đầu sách, mục lục, lời nói đầu, appendix có rules riêng.
- Nếu không đủ heading rõ, fallback tách chapter theo page ranges hoặc heading-like blocks.


## Module 6: Translation

Dịch phải chạy trên semantic units chứ không phải raw page text. Nếu không, bạn sẽ làm gãy caption, footnote và list.

### Thuật toán

1. Chọn block dịch được:

- heading
- paragraph
- caption
- footnote
- list item

2. Khóa các phần không nên dịch:

- URL
- code
- công thức
- ISBN, DOI, số tham chiếu

3. Gửi block sang engine dịch.
4. Chạy QA hậu dịch.
5. Nếu fail → retry hoặc gắn cờ review.

### Pseudo-code

```python
def translate_semantic_ir(semantic_ir, translator):
    for chapter in semantic_ir["chapters"]:
        for block in chapter["blocks"]:
            if not is_translatable(block):
                block.translated_text = block.text
                continue

            protected = protect_inline_tokens(block.text)
            vi = translator.translate(
                protected["text"],
                source_lang=detect_lang(block.text),
                target_lang="vi"
            )
            restored = restore_inline_tokens(vi, protected["tokens"])

            qa = qa_translation(block.text, restored)
            block.translated_text = restored
            block.translation_qa = qa

            if qa["status"] == "fail":
                block.review_required = True

    return semantic_ir
```


### QA hậu dịch

- Có mất số thứ tự list không.
- Có mất footnote marker không.
- Có mất ngoặc, quote, inline code không.
- Độ dài tăng/giảm bất thường.
- Có giữ đúng entity quan trọng không.


### Mẹo triển khai

Giữ cả `text` và `translated_text`. EPUB cuối có thể chọn:

- chỉ tiếng Việt
- song ngữ
- hoặc tiếng Việt + tooltip/source note


## Module 7: Compose EPUB

W3C nêu rõ EPUB package phải có manifest, spine và navigation document; navigation document là bắt buộc và phải nằm trong spine.[^4_11][^4_12]
EbookLib hỗ trợ tạo EPUB3, thêm nav, ncx, chapters và images, nên đây là lớp đóng gói hợp lý.[^4_13][^4_14]

### Thuật toán

1. Tạo `EpubBook`.
2. Set metadata, language, identifier.
3. Tạo CSS.
4. Tạo cover nếu có.
5. Tạo chapter XHTML từ semantic IR.
6. Add images.
7. Tạo TOC/nav.
8. Set spine.
9. Ghi EPUB.

### Pseudo-code

```python
def compose_epub(translated_ir, out_path):
    book = epub.EpubBook()
    book.set_identifier(make_book_id(translated_ir))
    book.set_title(translated_ir["meta"]["title"])
    book.set_language("vi")

    css = epub.EpubItem(
        uid="style_nav",
        file_name="styles/book.css",
        media_type="text/css",
        content=build_css()
    )
    book.add_item(css)

    chapters = []
    for i, chapter in enumerate(translated_ir["chapters"], 1):
        html = render_chapter_xhtml(chapter)
        item = epub.EpubHtml(
            title=chapter["title"],
            file_name=f"chap_{i:03d}.xhtml",
            lang="vi"
        )
        item.content = html
        book.add_item(item)
        chapters.append(item)

    for asset in collect_assets(translated_ir):
        img_item = epub.EpubItem(
            uid=asset["id"],
            file_name=asset["epub_path"],
            media_type=asset["media_type"],
            content=open(asset["src"], "rb").read()
        )
        book.add_item(img_item)

    book.toc = build_ebooklib_toc(translated_ir, chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav"] + chapters

    epub.write_epub(out_path, book)
    return out_path
```


### Render chapter XHTML

Mỗi chapter nên render semantic HTML:

- `h1/h2/h3`
- `p`
- `ol/ul/li`
- `figure/img/figcaption`
- `aside` cho note nếu cần


### Anchor ảnh đúng vị trí

Với reflow EPUB, “đúng vị trí” nên hiểu là:

- figure xuất hiện gần block tham chiếu/caption nhất
- thứ tự figure trong chapter bám reading order của IR
Nếu không đạt độ tin cậy, fallback trang đó thành full-page image hoặc fixed-layout chapter là hợp lý hơn cố reflow sai.[^4_11]


## Module 8: Validate

EPUBCheck là conformance checker chính thức cho EPUB publications và có thể chạy CLI hoặc qua Docker.[^4_1][^4_5]
Vì vậy validate không chỉ là “mở được file”, mà phải gồm validate spec + validate nội dung của riêng pipeline.

### Thuật toán

1. Chạy internal validation:

- ảnh có tồn tại không
- mọi link trong toc/nav có target không
- spine không rỗng
- chapter title không rỗng
- alt text coverage

2. Chạy EPUBCheck.
3. Parse report JSON/XML nếu có.
4. Tính quality score.

### Pseudo-code

```python
def validate_epub(epub_path):
    internal = run_internal_checks(epub_path)
    epubcheck = run_epubcheck(epub_path)

    return {
        "internal": internal,
        "epubcheck": epubcheck,
        "status": decide_pass_fail(internal, epubcheck)
    }
```


### Internal checks nên có

- `missing_images_count`
- `broken_href_count`
- `toc_target_mismatch_count`
- `untitled_chapter_count`
- `missing_alt_ratio`
- `pages_fallback_ratio`
- `translation_review_count`


## Orchestrator

Toàn pipeline nên có một orchestrator trung tâm, có resume và cache theo stage. Điều này rất quan trọng vì OCR và parse có thể tốn thời gian, và bạn không muốn chạy lại từ đầu chỉ vì lỗi ở bước compose.

### Pseudo-code

```python
def run_pipeline(pdf_path, cfg):
    detect = load_or_run("01_detect", lambda: detect_document(pdf_path))

    if needs_ocr(detect):
        ocr_result = load_or_run("03_ocr", lambda: ocr_document(pdf_path, detect, cfg))
        parse_input = ocr_result.get("ocr_pdf", pdf_path)
    else:
        parse_input = pdf_path

    parsed = load_or_run("04_parse", lambda: parse_document(parse_input, detect, cfg))
    semantic = load_or_run("05_semantics", lambda: classify_semantics(parsed))

    if cfg.translate_to_vi:
        translated = load_or_run("06_translate", lambda: translate_semantic_ir(semantic, cfg.translator))
    else:
        translated = semantic

    epub_path = load_or_run("07_epub", lambda: compose_epub(translated, cfg.output_epub))
    report = load_or_run("08_validate", lambda: validate_epub(epub_path))

    return {"epub": epub_path, "report": report}
```


## File outputs giữa các stage

Tôi khuyên mỗi stage xuất cả JSON lẫn artifact thực tế:

- `01_detect/document_profile.json`
- `02_normalize/page_0001_bin.png`
- `03_ocr/ocr.pdf` hoặc `page_0001_ocr.json`
- `04_parse/document_ir.json`
- `05_semantics/semantic_ir.json`
- `06_translate/translated_ir.json`
- `07_epub/book.epub`
- `08_validate/epubcheck.json`
- `08_validate/qa_report.json`

Cách này làm cho skill có thể:

- resume giữa chừng
- debug từng tài liệu khó
- cho phép human review ở bước semantics/translation


## Mapping sang Antigravity skill

Nếu sau này đóng gói thành skill, tôi sẽ ánh xạ các module thành capability rõ ràng:

- `detect_pdf_type`
- `normalize_scanned_pages`
- `ocr_pdf_pages`
- `parse_pdf_layout`
- `classify_document_semantics`
- `translate_document_blocks_vi`
- `compose_epub3`
- `validate_epub_output`

Skill chính chỉ điều phối và đọc/ghi artifact giữa các capability này. Cách tách này bền hơn nhiều so với nhồi toàn bộ logic vào một prompt dài.

## Dependency matrix

| Module | Python lib | System software |
| :-- | :-- | :-- |
| Detect | PyMuPDF | Không bắt buộc thêm [^4_2][^4_3] |
| Normalize | OpenCV, Pillow, pypdfium2 | Không bắt buộc thêm [^4_6][^4_15] |
| OCR | PyMuPDF, OCRmyPDF wrapper | Tesseract, OCRmyPDF, Ghostscript [^4_16][^4_8][^4_17] |
| Parse | PyMuPDF | Không bắt buộc thêm [^4_2][^4_3] |
| Semantics | Python thuần/rules | Không bắt buộc thêm |
| Translate | tuỳ engine | tuỳ engine |
| Compose EPUB | EbookLib | Không bắt buộc thêm [^4_13] |
| Validate | subprocess wrapper | EPUBCheck, Java hoặc Docker để chạy EPUBCheck [^4_1][^4_18] |

Bước tiếp theo hợp lý nhất là tôi viết cho bạn **bản spec kỹ thuật chi tiết của từng JSON schema** như `document_ir.json`, `semantic_ir.json`, `qa_report.json`, vì đó là phần quyết định pipeline có mở rộng được hay không.
<span style="display:none">[^4_19][^4_20][^4_21][^4_22][^4_23][^4_24][^4_25]</span>

<div align="center">⁂</div>

[^4_1]: https://github.com/w3c/epubcheck

[^4_2]: https://pymupdf.readthedocs.io/en/latest/app1.html

[^4_3]: https://pymupdf.readthedocs.io/en/latest/recipes-text.html

[^4_4]: https://stackoverflow.com/questions/56934304/ocring-pdfs-with-pages-that-contain-both-text-and-images

[^4_5]: https://www.w3.org/publishing/epubcheck/

[^4_6]: https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html

[^4_7]: https://ocrmypdf.readthedocs.io/_/downloads/en/v8.3.1/pdf/

[^4_8]: https://ocrmypdf.readthedocs.io/en/latest/installation.html

[^4_9]: https://github.com/ocrmypdf/OCRmyPDF/issues/1118

[^4_10]: https://www.w3.org/TR/epub-a11y-tech-12/

[^4_11]: https://www.w3.org/publishing/epub32/epub-packages.html

[^4_12]: https://www.w3.org/publishing/epub32/epub-spec.html

[^4_13]: https://docs.sourcefabric.org/projects/ebooklib/en/latest/tutorial.html

[^4_14]: https://pypi.org/project/EbookLib/

[^4_15]: https://pypi.org/project/pypdfium2/3.5.0/

[^4_16]: https://pymupdf.readthedocs.io/en/latest/recipes-ocr.html

[^4_17]: https://ghostscript.readthedocs.io/en/latest/Install.html

[^4_18]: https://github.com/w3c/epubcheck/releases

[^4_19]: https://github.com/topics/epub-validator

[^4_20]: https://likecoin.github.io/epubcheck-ts/docs/

[^4_21]: https://github.com/chialab/epubchecker

[^4_22]: https://www.youtube.com/watch?v=DSsqzKA_hPg

[^4_23]: https://daisy.org/activities/projects/epubcheck/

[^4_24]: https://pypi.org/project/epubcheck/

[^4_25]: https://www.linkedin.com/pulse/converting-scanned-pdf-text-made-simpler-python-joseph


---

# viết bản spec kỹ thuật chi tiết của từng JSON schema

Được. Ở mức kỹ thuật, tôi khuyên toàn bộ pipeline dùng **JSON Schema Draft 2020-12** làm chuẩn mô tả schema, vì đây là draft hiện hành phổ biến, có `$defs`, `unevaluatedProperties`, và cấu trúc phù hợp cho hệ thống artifact nhiều tầng.[^5_1][^5_2]
Tôi sẽ viết spec theo kiểu “contract giữa các module”, tức là mỗi stage có một file JSON đầu ra riêng, có version rõ ràng, có trường bắt buộc, có enum, và có chỗ để lưu provenance/debug.[^5_3][^5_1]

## Quy ước chung

Mọi schema nên có các trường nền giống nhau để sau này dễ trace lỗi và resume pipeline. JSON Schema 2020-12 hỗ trợ mô tả rất tốt các object lồng nhau và reusable definitions qua `$defs`, nên bạn nên thiết kế một bộ base types dùng lại giữa các schema.[^5_1]

### Quy ước bắt buộc cho mọi file JSON

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "schema_name": "string",
  "schema_version": "1.0.0",
  "pipeline_run_id": "uuid-or-hash",
  "created_at": "ISO-8601 datetime",
  "source_document_id": "stable-doc-id",
  "source_file": {
    "path": "string",
    "sha256": "hex",
    "size_bytes": 123,
    "mime_type": "application/pdf"
  },
  "generator": {
    "name": "pdf2epub-skill",
    "version": "string"
  }
}
```


### Base definitions dùng chung

```json
{
  "$defs": {
    "BBox": {
      "type": "array",
      "minItems": 4,
      "maxItems": 4,
      "items": { "type": "number" },
      "description": "[x0, y0, x1, y1] theo hệ toạ độ trang."
    },
    "Confidence": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "LanguageCode": {
      "type": "string",
      "pattern": "^[a-z]{2,3}(-[A-Z]{2})?$"
    },
    "Provenance": {
      "type": "object",
      "required": ["stage", "method"],
      "properties": {
        "stage": { "type": "string" },
        "method": { "type": "string" },
        "engine": { "type": "string" },
        "engine_version": { "type": "string" },
        "notes": { "type": "string" }
      },
      "additionalProperties": false
    },
    "PageRef": {
      "type": "object",
      "required": ["page_no"],
      "properties": {
        "page_no": { "type": "integer", "minimum": 0 },
        "page_label": { "type": "string" }
      },
      "additionalProperties": false
    },
    "AssetRef": {
      "type": "object",
      "required": ["asset_id", "path", "media_type"],
      "properties": {
        "asset_id": { "type": "string" },
        "path": { "type": "string" },
        "media_type": { "type": "string" },
        "sha256": { "type": "string" },
        "width": { "type": "integer", "minimum": 1 },
        "height": { "type": "integer", "minimum": 1 }
      },
      "additionalProperties": false
    }
  }
}
```


## 1) document_profile.json

Đây là output của module detect. Nó quyết định route xử lý từng trang và cờ tổng quan cho toàn tài liệu. Việc detect theo block/span của PyMuPDF rất hợp vì PyMuPDF có thể trích blocks, dict, spans và thông tin bbox phục vụ routing.[^5_4][^5_5]

### Mục đích

- Xác định PDF native/scan/mixed.
- Chọn route cho từng trang.
- Ghi feature thô để audit heuristic.


### Cấu trúc

```json
{
  "schema_name": "document_profile",
  "schema_version": "1.0.0",
  "document_summary": {
    "page_count": 0,
    "detected_primary_language": "en",
    "pdf_type": "native|scan|mixed",
    "default_route": "native|ocr|hybrid",
    "has_complex_layout": true,
    "has_many_images": false,
    "needs_ocr": true
  },
  "pages": [
    {
      "page_no": 0,
      "page_label": "1",
      "width": 595.0,
      "height": 842.0,
      "rotation": 0,
      "features": {
        "native_char_count": 1234,
        "text_block_count": 19,
        "font_span_count": 61,
        "image_count": 3,
        "image_area_ratio": 0.44,
        "fragmentation_score": 0.38,
        "column_count_estimate": 2,
        "header_footer_repeat_score": 0.77
      },
      "route": {
        "selected": "hybrid",
        "reasons": ["two_column_layout", "high_image_density"],
        "confidence": 0.83
      }
    }
  ]
}
```


### Schema logic

- `document_summary.pdf_type` enum: `native`, `scan`, `mixed`.
- `route.selected` enum: `native`, `ocr`, `hybrid`, `fixed-layout-candidate`.
- `features.*` giữ dạng số để sau này tuning heuristic dễ hơn.
- `reasons` là list machine-readable, không chỉ text tự do.


### JSON Schema rút gọn

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["schema_name", "schema_version", "document_summary", "pages"],
  "properties": {
    "schema_name": { "const": "document_profile" },
    "schema_version": { "type": "string" },
    "document_summary": {
      "type": "object",
      "required": ["page_count", "pdf_type", "default_route", "needs_ocr"],
      "properties": {
        "page_count": { "type": "integer", "minimum": 1 },
        "detected_primary_language": { "$ref": "#/$defs/LanguageCode" },
        "pdf_type": { "enum": ["native", "scan", "mixed"] },
        "default_route": { "enum": ["native", "ocr", "hybrid"] },
        "has_complex_layout": { "type": "boolean" },
        "has_many_images": { "type": "boolean" },
        "needs_ocr": { "type": "boolean" }
      },
      "additionalProperties": false
    },
    "pages": {
      "type": "array",
      "items": { "$ref": "#/$defs/DocumentProfilePage" }
    }
  }
}
```


## 2) normalization_report.json

Đây là output của stage normalize/preprocessing. Tesseract docs nhấn mạnh chất lượng OCR bị ảnh hưởng bởi deskew, binarisation, noise, resolution, nên schema này cần lưu **mọi biến thể preprocessing và variant được chọn** để debug.[^5_6]

### Mục đích

- Lưu góc deskew.
- Lưu các file ảnh variant.
- Lưu variant được chọn cho OCR.


### Cấu trúc

```json
{
  "schema_name": "normalization_report",
  "schema_version": "1.0.0",
  "pages": [
    {
      "page_no": 0,
      "input_render": {
        "dpi": 300,
        "renderer": "pypdfium2",
        "asset": {
          "asset_id": "page-0000-render",
          "path": "data/work/02_normalize/page_0000/render.png",
          "media_type": "image/png",
          "width": 2480,
          "height": 3508
        }
      },
      "operations": [
        { "name": "grayscale" },
        { "name": "deskew", "params": { "angle_deg": -1.72 } },
        { "name": "threshold", "params": { "method": "otsu" } },
        { "name": "denoise", "params": { "method": "median", "kernel": 3 } }
      ],
      "variants": [
        {
          "variant_id": "deskewed_otsu",
          "asset": {
            "asset_id": "page-0000-deskewed-otsu",
            "path": "data/work/02_normalize/page_0000/deskewed_otsu.png",
            "media_type": "image/png"
          },
          "quality_metrics": {
            "estimated_skew_after": 0.05,
            "foreground_ratio": 0.22
          }
        }
      ],
      "selected_variant_id": "deskewed_otsu"
    }
  ]
}
```


### Điểm thiết kế

- `operations` là log pipeline.
- `variants` tách riêng để có thể OCR retry với variant khác.
- `quality_metrics` để sau này chọn variant tự động.


## 3) ocr_report.json

OCRmyPDF và Tesseract có nhiều mode khác nhau; schema OCR phải đủ giàu để lưu engine, ngôn ngữ, PSM, coverage, confidence và fallback chain. `--skip-text` cũng là một quyết định quan trọng ở mixed PDFs nên nên được ghi lại ở mức run metadata.[^5_7][^5_6]

### Mục đích

- Ghi mọi quyết định OCR.
- Cho phép audit trang nào OCR tốt/xấu.
- Cho phép retry chỉ những trang fail.


### Cấu trúc

```json
{
  "schema_name": "ocr_report",
  "schema_version": "1.0.0",
  "run_mode": "ocrmypdf|page_ocr|none",
  "run_config": {
    "languages": ["eng", "vie"],
    "skip_text": true,
    "default_psm": 3
  },
  "ocr_output_pdf": {
    "path": "data/work/03_ocr/ocr.pdf",
    "sha256": "..."
  },
  "pages": [
    {
      "page_no": 0,
      "ocr_applied": true,
      "engine": {
        "name": "tesseract",
        "version": "5.x",
        "psm": 11,
        "languages": ["eng"]
      },
      "input_variant_id": "deskewed_otsu",
      "metrics": {
        "text_coverage_ratio": 0.87,
        "avg_word_confidence": 0.79,
        "low_confidence_ratio": 0.12
      },
      "outputs": {
        "raw_text_path": "data/work/03_ocr/page_0000/raw.txt",
        "hocr_path": "data/work/03_ocr/page_0000/page.hocr",
        "tsv_path": "data/work/03_ocr/page_0000/page.tsv"
      },
      "fallback_chain": [
        { "engine": "tesseract", "psm": 3, "accepted": false },
        { "engine": "tesseract", "psm": 11, "accepted": true }
      ]
    }
  ]
}
```


### Điểm thiết kế

- `ocr_output_pdf` có thể có hoặc không; bắt buộc nếu mode là `ocrmypdf`.
- `fallback_chain` rất quan trọng để tuning.
- `avg_word_confidence` là số tổng hợp, không thay thế word-level TSV.


## 4) document_ir.json

Đây là schema quan trọng nhất. Nó phản ánh parse layout theo block/line/span. PyMuPDF text extraction model xoay quanh blocks, lines, spans và bbox, nên JSON này phải gần sát model đó để giữ fidelity tối đa trước khi semantic hóa.[^5_5][^5_4]

### Mục đích

- Là representation trung gian giàu thông tin nhất.
- Là input cho semantics, translation, image anchoring.


### Cấu trúc cấp cao

```json
{
  "schema_name": "document_ir",
  "schema_version": "1.0.0",
  "document_meta": {
    "title": "string",
    "author": "string",
    "page_count": 100,
    "detected_languages": ["en"]
  },
  "pages": [
    {
      "page_no": 0,
      "width": 595.0,
      "height": 842.0,
      "route_used": "native|ocr|hybrid",
      "blocks": [],
      "figures": [],
      "tables": [],
      "header_candidates": [],
      "footer_candidates": []
    }
  ]
}
```


### Block schema

```json
{
  "id": "blk-p0000-0001",
  "page_no": 0,
  "bbox": [10, 20, 100, 50],
  "block_type": "text|image|table|unknown",
  "reading_order": 7,
  "source": "native|ocr|merged",
  "lines": [
    {
      "bbox": [10, 20, 100, 30],
      "writing_mode": "ltr",
      "spans": [
        {
          "text": "Chapter 1",
          "bbox": [10, 20, 80, 30],
          "origin": [10, 28],
          "font": "Times-Bold",
          "size": 18.0,
          "flags": 20,
          "color": "#000000",
          "ascender": 0.9,
          "descender": -0.2,
          "confidence": 0.99
        }
      ]
    }
  ],
  "debug": {
    "raw_block_index": 1
  }
}
```


### Figure schema

```json
{
  "id": "fig-p0000-0001",
  "page_no": 0,
  "bbox": [100, 200, 400, 500],
  "asset": {
    "asset_id": "img-p0000-0001",
    "path": "data/work/04_parse/assets/img-p0000-0001.png",
    "media_type": "image/png",
    "width": 1200,
    "height": 900
  },
  "caption_candidate_block_ids": ["blk-p0000-0009"],
  "linked_caption_block_id": "blk-p0000-0009",
  "anchor_reading_order": 8
}
```


### Table schema

```json
{
  "id": "tbl-p0002-0001",
  "page_no": 2,
  "bbox": [50, 300, 500, 600],
  "detection_method": "heuristic|ocr|manual-review",
  "cells": [],
  "fallback_asset": {
    "asset_id": "tbl-img-p0002-0001",
    "path": "data/work/04_parse/assets/tbl-p0002-0001.png",
    "media_type": "image/png"
  }
}
```


### Vì sao schema này phải giàu

- Semantics cần font size, bbox, whitespace.
- Translation cần biết block source và confidence.
- EPUB compose cần asset refs và reading order.
- QA cần trace ngược từng block.


## 5) semantic_ir.json

Schema này là output sau khi block được gán ngữ nghĩa. W3C accessibility techniques yêu cầu heading rõ, có title content document, và cấu trúc heading hợp lý, nên semantic IR phải mang được chapter structure, heading tree và toc candidates.[^5_8]

### Mục đích

- Chuyển block layout thành block semantic.
- Phân chapter và tạo TOC logic.


### Cấu trúc

```json
{
  "schema_name": "semantic_ir",
  "schema_version": "1.0.0",
  "document_structure": {
    "frontmatter": [],
    "bodymatter": [],
    "backmatter": []
  },
  "chapters": [
    {
      "chapter_id": "chap-001",
      "title": "Giới thiệu",
      "source_title": "Introduction",
      "page_start": 0,
      "page_end": 9,
      "items": [
        {
          "id": "sem-0001",
          "source_block_ids": ["blk-p0000-0001"],
          "semantic_type": "heading",
          "level": 1,
          "text": "Introduction",
          "confidence": 0.93
        },
        {
          "id": "sem-0002",
          "source_block_ids": ["blk-p0000-0002", "blk-p0000-0003"],
          "semantic_type": "paragraph",
          "text": "....",
          "confidence": 0.88
        },
        {
          "id": "sem-0003",
          "source_block_ids": ["blk-p0000-0009"],
          "semantic_type": "figure_caption",
          "figure_ref": "fig-p0000-0001",
          "text": "Figure 1. ..."
        }
      ]
    }
  ],
  "toc_candidates": [
    {
      "target_chapter_id": "chap-001",
      "label": "Introduction",
      "level": 1,
      "source_semantic_id": "sem-0001"
    }
  ]
}
```


### Enum khuyến nghị cho `semantic_type`

- `heading`
- `paragraph`
- `list`
- `list_item`
- `figure`
- `figure_caption`
- `table`
- `table_caption`
- `footnote`
- `blockquote`
- `code_block`
- `frontmatter_title`
- `header_footer_excluded`
- `page_break_marker`


### Quy tắc

- `source_block_ids` bắt buộc để trace nguồn.
- `level` chỉ bắt buộc với `heading`.
- `figure_ref` bắt buộc với `figure_caption`.
- `header_footer_excluded` không nên đi vào compose stage.


## 6) translated_ir.json

Schema này giữ song song bản gốc và bản dịch. Đây là cách an toàn nhất để không mất provenance khi QA hoặc khi muốn xuất song ngữ sau này.

### Mục đích

- Lưu text nguồn, text đích, review flags, QA dịch.


### Cấu trúc

```json
{
  "schema_name": "translated_ir",
  "schema_version": "1.0.0",
  "target_language": "vi",
  "translation_engine": {
    "name": "string",
    "version": "string"
  },
  "chapters": [
    {
      "chapter_id": "chap-001",
      "title": "Giới thiệu",
      "items": [
        {
          "id": "sem-0002",
          "semantic_type": "paragraph",
          "source_text": "This is a paragraph.",
          "translated_text": "Đây là một đoạn văn.",
          "source_language": "en",
          "target_language": "vi",
          "translation_status": "translated|copied|review_required|failed",
          "qa": {
            "length_ratio": 1.11,
            "lost_numeric_token": false,
            "lost_footnote_marker": false,
            "protected_token_errors": 0
          }
        }
      ]
    }
  ]
}
```


### Rule quan trọng

- `translation_status` phải có enum chặt.
- `source_text` không được ghi đè.
- `translated_text` có thể trùng `source_text` nếu block không cần dịch.
- `qa` phải là object machine-readable, không chỉ mô tả bằng text.


## 7) page_map.json

EPUB không giữ khái niệm trang như PDF, nên nếu muốn đối chiếu nguồn thì cần page map riêng. Đây là schema phụ nhưng cực hữu ích cho review.

### Mục đích

- Map từ page PDF gốc sang chapter/item EPUB.
- Giúp trace câu/ảnh quay về trang nguồn.


### Cấu trúc

```json
{
  "schema_name": "page_map",
  "schema_version": "1.0.0",
  "entries": [
    {
      "page_no": 0,
      "chapter_id": "chap-001",
      "semantic_item_ids": ["sem-0001", "sem-0002", "sem-0003"],
      "epub_file": "chap_001.xhtml",
      "anchor_ids": ["sem-0001", "sem-0002", "sem-0003"]
    }
  ]
}
```


### Ứng dụng

- Review “trang 25 PDF đã sang đoạn nào trong EPUB”.
- Page-list nav nếu sau này muốn tạo navigation nâng cao.


## 8) epub_manifest.json

Schema này mô tả logic compose trước khi viết EPUB thật. Nó không thay thế OPF, mà là build manifest nội bộ. EPUB Packages 3.2 yêu cầu nav document là thành phần bắt buộc, và tài nguyên được link từ nav phải có mặt trong spine theo đúng logic đọc.[^5_9][^5_10][^5_11]

### Mục đích

- Là blueprint cho compose stage.
- Kiểm được toc/spine trước khi đóng gói.


### Cấu trúc

```json
{
  "schema_name": "epub_manifest",
  "schema_version": "1.0.0",
  "metadata": {
    "identifier": "urn:uuid:...",
    "title": "Tên sách",
    "language": "vi",
    "creator": "Unknown",
    "page_progression_direction": "default|ltr|rtl"
  },
  "resources": [
    {
      "id": "nav",
      "href": "nav.xhtml",
      "media_type": "application/xhtml+xml",
      "properties": ["nav"]
    },
    {
      "id": "chap_001",
      "href": "chap_001.xhtml",
      "media_type": "application/xhtml+xml",
      "properties": []
    },
    {
      "id": "img_001",
      "href": "images/img_001.png",
      "media_type": "image/png",
      "properties": []
    }
  ],
  "spine": [
    { "idref": "nav", "linear": "no" },
    { "idref": "chap_001", "linear": "yes" }
  ],
  "toc": [
    {
      "label": "Giới thiệu",
      "href": "chap_001.xhtml#sem-0001",
      "level": 1
    }
  ]
}
```


### Rule

- `resources` item có `properties:["nav"]` phải tồn tại đúng một lần.
- `toc.href` phải trỏ tới tài nguyên nằm trong spine theo thứ tự hợp lệ.[^5_10][^5_9]
- `page_progression_direction` nên explicit nếu tài liệu RTL.


## 9) qa_report.json

Schema cuối cùng để tổng hợp chất lượng. EPUBCheck là công cụ kiểm chuẩn EPUB được W3C/DAISY duy trì, nên bạn nên lưu cả kết quả internal QA và kết quả EPUBCheck bên ngoài.[^5_12][^5_13]

### Mục đích

- Cho pass/fail pipeline.
- Cho biết phần nào cần human review.


### Cấu trúc

```json
{
  "schema_name": "qa_report",
  "schema_version": "1.0.0",
  "summary": {
    "status": "pass|warn|fail",
    "quality_score": 0.89,
    "review_required": true
  },
  "metrics": {
    "ocr_pages": 22,
    "avg_ocr_confidence": 0.81,
    "missing_images_count": 0,
    "broken_href_count": 0,
    "missing_alt_count": 3,
    "fallback_page_count": 5,
    "translation_review_count": 12
  },
  "issues": [
    {
      "severity": "warning|error",
      "code": "MISSING_ALT",
      "page_no": 4,
      "semantic_item_id": "sem-0099",
      "message": "Figure is missing alt text."
    }
  ],
  "epubcheck": {
    "ran": true,
    "exit_code": 0,
    "report_path": "data/work/08_validate/epubcheck.json"
  }
}
```


### Rule

- `summary.status` do rule engine quyết định từ metric + issues.
- `issues.code` nên dùng danh sách code cố định để dashboard hóa.


## Bộ code lỗi chuẩn

Tôi khuyên định nghĩa mã lỗi thống nhất từ đầu:

- `OCR_LOW_CONFIDENCE`
- `OCR_TEXT_COVERAGE_LOW`
- `READING_ORDER_UNCERTAIN`
- `HEADER_FOOTER_NOT_FILTERED`
- `FIGURE_CAPTION_UNLINKED`
- `TABLE_FALLBACK_IMAGE_USED`
- `TRANSLATION_PROTECTED_TOKEN_LOST`
- `TRANSLATION_REVIEW_REQUIRED`
- `EPUB_NAV_MISSING`
- `EPUB_SPINE_INVALID`
- `EPUB_BROKEN_HREF`
- `EPUB_MISSING_ALT`

Làm vậy sẽ dễ tự động hoá QA hơn rất nhiều.

## Quan hệ giữa các schema

Luồng phụ thuộc nên là:

1. `document_profile.json`
2. `normalization_report.json`
3. `ocr_report.json`
4. `document_ir.json`
5. `semantic_ir.json`
6. `translated_ir.json`
7. `page_map.json`
8. `epub_manifest.json`
9. `qa_report.json`

Các quan hệ khóa ngoại logic:

- `semantic_ir.source_block_ids` → `document_ir.blocks.id`
- `translated_ir.items.id` → `semantic_ir.items.id`
- `page_map.semantic_item_ids` → `semantic_ir.items.id`
- `epub_manifest.toc.href` → anchor được render từ `translated_ir`
- `qa_report.semantic_item_id` → `translated_ir` hoặc `semantic_ir`


## Quy tắc versioning

Mọi schema nên có:

- `schema_name`
- `schema_version`
- `compatibility` nếu cần

Khuyến nghị:

- Tăng patch khi thêm field optional.
- Tăng minor khi thêm enum hoặc object optional mới.
- Tăng major khi đổi nghĩa field, đổi ID model, hoặc đổi quan hệ giữa schema.


## Khuyến nghị thực thi

Ở giai đoạn đầu, bạn chưa cần viết full JSON Schema cho toàn bộ hệ thống cùng lúc. Tốt nhất là khóa trước 4 schema lõi:

- `document_profile.json`
- `document_ir.json`
- `semantic_ir.json`
- `qa_report.json`

Nếu 4 schema này tốt, các schema còn lại chủ yếu là mở rộng tự nhiên từ pipeline.

Bước tiếp theo hiệu quả nhất là tôi viết cho bạn **bản JSON Schema hoàn chỉnh, machine-valid, theo Draft 2020-12** cho 4 schema lõi trước, rồi mới mở rộng sang các schema còn lại.
<span style="display:none">[^5_14][^5_15][^5_16][^5_17][^5_18][^5_19][^5_20][^5_21]</span>

<div align="center">⁂</div>

[^5_1]: https://json-schema.org/draft/2020-12

[^5_2]: https://json-schema.org/specification

[^5_3]: https://ajv.js.org/json-schema.html

[^5_4]: https://pymupdf.readthedocs.io/en/latest/textpage.html

[^5_5]: https://pymupdf.readthedocs.io/en/latest/app1.html

[^5_6]: https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html

[^5_7]: https://ocrmypdf.readthedocs.io/_/downloads/en/v8.3.1/pdf/

[^5_8]: https://www.w3.org/TR/epub-a11y-tech-12/

[^5_9]: https://github.com/w3c/epub-specs/issues/1283

[^5_10]: https://www.w3.org/publishing/epub32/epub-packages.html

[^5_11]: https://www.w3.org/publishing/epub32/epub-spec.html

[^5_12]: https://github.com/w3c/epubcheck

[^5_13]: https://www.w3.org/publishing/epubcheck/

[^5_14]: https://www.learnjsonschema.com/2020-12/

[^5_15]: https://www.iso20022.org/sites/default/files/media/file/ISO_20022_Generation_of_JSON_Schema_Draft_2020_12_for_ISO_20022_2013_10June2025.pdf

[^5_16]: https://cimtool-builders.ucaiug.io/shipped-builders/json-schema-draft-2020-12/builder.html

[^5_17]: https://github.com/pymupdf/PyMuPDF/discussions/978

[^5_18]: https://github.com/asyncapi/spec/issues/596

[^5_19]: https://format.mtm.se/nordic_epub/2020-1/

[^5_20]: https://github.com/pymupdf/PyMuPDF/issues/3164

[^5_21]: https://modelcontextprotocol.io/seps/1613-establish-json-schema-2020-12-as-default-dialect-f

