==================================================
                NETSTARE - README
==================================================

NetStare adalah aplikasi berbasis Flask yang berfungsi sebagai
alat monitoring dan troubleshooting jaringan dengan tampilan web
modern. Aplikasi ini menyediakan fitur seperti whoami, DNS Lookup, Ping,
Network Scan, Port Scan, dan WiFi Scanner (khusus Linux).

==================================================
1. STRUKTUR FOLDER
==================================================

NetStare/
│
├── app.py                → File utama Flask
│
├── static/               → File statis
│     ├── netstare.jpg
│     ├── style.css
│     └── script.js
│
└── templates/
      └── index.html      → Tampilan utama aplikasi

Pastikan struktur folder tidak berubah agar aplikasi dapat
berjalan dengan benar.

==================================================
2. CARA MENJALANKAN APLIKASI
==================================================

SYARAT:
- Python 3.8+
- Flask
- psutil
- Sistem operasi Linux (untuk fitur WiFi scanner)

LANGKAH-LANGKAH:

1. Masuk ke folder aplikasi:
   > cd NetStare

2. Install library yang dibutuhkan:
   > pip install flask psutil

3. Jalankan aplikasi Flask:
   > sudo python3 app.py

4. Jika berjalan dengan benar, akan muncul pesan:
   * Running on http://127.0.0.1:5000

5. Buka browser dan akses:
   http://127.0.0.1:5000 atau http://localhost:5000

==================================================
3. DESKRIPSI FITUR APLIKASI
==================================================

--------------------------------------------------
A. WHOAMI
--------------------------------------------------
Menampilkan:
- Hostname komputer
- Semua alamat IPv4 dari interface jaringan (eth0, wlan0, dll)

--------------------------------------------------
B. DNS LOOKUP
--------------------------------------------------
Masukkan domain atau IP.
Fungsi:
- Jika input domain → resolve IPv4 address
- Jika input IPv4 → reverse lookup hostname

--------------------------------------------------
C. PING (Realtime)
--------------------------------------------------
Melakukan ping 5 kali secara realtime menggunakan Server-Sent Events (SSE).
- Masukkan IP atau host
- Hasil muncul baris per baris dalam tabel

--------------------------------------------------
D. NETWORK SCANNER
--------------------------------------------------
Mendeteksi host aktif di jaringan menggunakan ping cepat.

Format input:
- CIDR: 192.168.1.0/24
- Range: 192.168.1.10-192.168.1.50
- Single IP: 192.168.1.1

Menampilkan IP, MAC Address, waktu respons, dan status.

--------------------------------------------------
E. PORT SCANNER
--------------------------------------------------
Melakukan scan port TCP terhadap host tertentu.

Format port:
- Kosong → scan port umum (22,80,443, dll)
- Isikan sendiri → contoh: 21,22,80,443

Hasil:
- Port
- Status (open)
- Service

--------------------------------------------------
F. WIFI SCANNER (Linux Only)
--------------------------------------------------
Menggunakan `nmcli` untuk mendeteksi jaringan WiFi.
Tekan tombol Scan / Stop untuk memulai polling realtime.

Menampilkan:
- SSID
- Signal
- MAC (BSSID)
- Vendor (OUI lookup)
- Channel & Band
- Security (WEP/WPA/WPA2/Open)

==================================================
4. CATATAN PENTING
==================================================

- Untuk fitur WiFi Scanner, sistem harus Linux.
- Pastikan Anda memiliki hak akses untuk menjalankan perintah:
  - nmcli
  - arp
- Jika dijalankan di Windows, fitur WiFi mungkin tidak berfungsi.

==================================================
5. KONTAK / PENGEMBANG
==================================================

Aplikasi ini dibuat untuk keperluan belajar, analisis jaringan, dan troubleshooting.
