\# Həftə 4 Hesabatı — Etibarsız API-dən idempotent pipeline



\- \*\*Tələbə ID:\*\* 2026201123

\- \*\*Şəhər:\*\* Lənkəran

\- \*\*Sensor sayı:\*\* 6

\- \*\*Test tarixi:\*\* 2026-11-03



\## 1. Extract və Retry Statistikası (`logs/pipeline.log`)



`logs/pipeline.log` faylına əsasən `2026-11-03` tarixi üçün icra nəticələri:



| Göstərici | Dəyər |

| :--- | :---: |

| Cəmi API sorğusu | 14 |

| Uğurlu cavab (`200 OK`) | 8 |

| `429 Too Many Requests` | 2 |

| `503 Service Unavailable` | 4 |

| Cəmi təkrar cəhd (retry) | 6 |

| Ən uzun gözləmə müddəti | 4.54 saniyə (`page=7`, `status=503`) |

| Çıxarılan cəmi qeyd | 144 (8 səhifə, `per\_page=20`) |



\## 2. Silver və Gold Qatları



\- \*\*Silver:\*\* `silver/2026-11-03/readings.parquet` (144 qeyd).

\- \*\*Gold:\*\* `gold/pipeline.duckdb` (6 sensor).

\- \*\*İdempotentlik:\*\* `2026-11-03` tarixi üçün load mərhələsi ardıcıl 2 dəfə işə salınıb (`00:54:47` və `00:55:33`), hər iki halda `Sensors loaded: 6` qeydə alınıb və təkrar qeyd yaranmayıb.




## 3. Gold Cədvəlində PM2.5 > 35 Analizi

`gold/pipeline.duckdb` (`gold_sensor_daily` cədvəli) üzrə `2026-11-03` tarixli nəticələr:

| Sensor | Şəhər | Tarix | Orta temp (°C) | Maks PM2.5 | PM2.5 > 35 saat sayı |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **S36-1** | Lənkəran | 2026-11-03 | 12.48 | 44.3 | **7** |
| **S36-5** | Lənkəran | 2026-11-03 | 11.11 | 45.6 | **7** |
| S36-2 | Lənkəran | 2026-11-03 | 13.00 | 47.7 | 4 |
| S36-6 | Lənkəran | 2026-11-03 | 10.27 | **59.5** | 4 |
| S36-3 | Lənkəran | 2026-11-03 | 12.25 | 41.8 | 3 |
| S36-4 | Lənkəran | 2026-11-03 | 10.04 | 40.3 | 3 |

- **PM2.5 > 35 həddini ən çox aşan sensorlar:** `S36-1` və `S36-5` (hər biri `2026-11-03` tarixində **7 saat**).
- **Ən yüksək maksimum PM2.5:** `S36-6` (**59.5**).


\## 4. Öyrənilən Alətlər və Yanaşmalar



\- \*\*`curl -i`:\*\* HTTP status kodlarını və `Retry-After` kimi cavab başlıqlarını Python kodu yazmadan birbaşa terminalda yoxlamağa imkan verdi.

\- \*\*Airflow CLI (`airflow dags test`):\*\* Bütün UI-ı qaldırmadan DA
G məntiqini tək bir tarix (`ds`) üçün terminalda tez sınaqdan keçirmək üçün faydalıdır.

