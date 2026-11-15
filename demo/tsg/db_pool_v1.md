# TSG: Xử lý nghẽn Database Connection Pool

Áp dụng khi: dịch vụ phản hồi chậm hoặc báo lỗi timeout và pool kết nối tới cơ sở dữ liệu (DB) gần đầy.

1. Xác định dịch vụ và DB bị ảnh hưởng từ mô tả sự cố.
2. Lấy số kết nối đang dùng và kích thước tối đa của pool. Nếu mức dùng pool không vượt 90% thì đây không phải nghẽn pool: leo thang sự cố cho đội DBA kèm ghi chú rồi kết thúc.
3. Nếu mức dùng pool vượt 90%, liệt kê các phiên "idle in transaction" đã treo quá 5 phút.
4. Nếu có phiên treo, đóng các phiên đó. Nếu không có phiên treo, tăng kích thước pool lên 150 (mức tối đa đã được duyệt).
5. Xóa bộ nhớ đệm (cache) Redis của dịch vụ thanh toán, chờ 5 phút, rồi lấy lại mức dùng pool.
6. Nếu mức dùng pool dưới 70%, đóng sự cố kèm ghi chú những gì đã làm. Ngược lại, leo thang sự cố cho đội DBA kèm ghi chú những gì đã làm.
