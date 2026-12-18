\# Qərar Jurnalı (DECISIONS.md)



\## 1. Retry strategiyası və gecikmə

\- \*\*Qərar:\*\* Eksponensial backoff + jitter və `Retry-After` başlığına hörmət (maksimum retry ilə).

\- \*\*Rədd edilən alternativ:\*\* Sabit intervallı retry (məsələn, hər dəfə tam 2 saniyə gözləmək).

\- \*\*Səbəb:\*\* Sabit gecikmə çoxsaylı klient eyni anda sorğu göndərdikdə serveri yenidən yükləyir ("thundering herd" effekti). Jitter gözləmə vaxtlarını paylayaraq serverə düşən yükü azaldır.



\## 2. İdempotentlik üsulu

\- \*\*Qərar:\*\* Gold cədvəlində `(sensor, day)` açarı üzrə \*\*upsert\*\* (`ON CONFLICT`).

\- \*\*Rədd edilən alternativ:\*\* Hər dəfə `INSERT` etmək və ya bütün cədvəli `DROP/CREATE` etmək.

\- \*\*Səbəb:\*\* Sadə `INSERT` eyni günü iki dəfə işlətdikdə dublikat yaradır; tam silib yazmaq isə tarixçəni itirir. Upsert həm dublikatın qarşısını alır, həm də köhnə günləri qoruyur.



\## 3. Partisiyalama

\- \*\*Qərar:\*\* Bronze və Silver qatlarında məlumatları tarixə görə qovluqlarda saxlamaq (`bronze/<tarix>/page\_<n>.json`, `silver/<tarix>/readings.parquet`).

\- \*\*Rədd edilən alternativ:\*\* Bütün günlərin məlumatlarını tək bir böyük JSON/Parquet faylında saxlamaq.

\- \*\*Səbəb:\*\* Tarix üzrə partisiyalama tək bir günün məlumatını yenidən işləməyi (backfill və idempotentliyi) asanlaşdırır və oxuma sürətini artırır.

