
# Тавтай морил - Миний анхны төсөл
Энэ бол миний Программ хангамж хөгжүүлэлтийн процесс хичээлийн анхны төсөл.

   ## Багийн гишүүд
   - Э.Энхсаруул (Product Owner)
   - Х.Дэлгэр (Scrum Master)
   - Ч.Оюумаа (Developer)
   

   ## Төслийн зорилго
   Энэ төслөөр бид Scrum аргачлалыг дагаж, жижиг веб аппликейшн хөгжүүлэх болно.

   ## Лаб 8 — Docker (мобайл апп-ын backend)
   Flutter мобайл апп нь Docker дотор ажиллах REST API (FastAPI) руу хүсэлт илгээнэ; өгөгдөл PostgreSQL-д хадгалагдана.

   ```
   docker build -t plant-api:1.0 .
   docker run -d -p 3000:3000 --name plant-api plant-api:1.0   # SQLite-тэй, ганцаараа
   docker compose up -d --build                                # API + PostgreSQL хамт
   ```
   - API баримт: http://localhost:3000/docs
   - Flutter холболт: `mobile/plant_api.dart` (Android emulator → `http://10.0.2.2:3000`)

   ## Лаб 13 — Prometheus + Grafana хяналтын самбар
   API нь `/metrics` endpoint-оор metric экспортлоно → Prometheus 5 сек тутам цуглуулна → Grafana dashboard дээр харуулна.

   ```
   docker compose up -d --build                      # API + DB + Prometheus + Grafana
   docker compose exec api python scripts/load_test.py   # 2 минут хиймэл ачаалал
   ```
   - Metrics: http://localhost:3000/metrics
   - Prometheus: http://localhost:9090 (Status → Targets, Alerts)
   - Grafana: http://localhost:3001 (admin / admin) → "Plant API — Хяналтын самбар (Лаб 13)"
   - Дэлгэрэнгүй: [`reports/lab13/README.md`](reports/lab13/README.md)
   
   ![Metrics](reports/lab13/metrics.png)
   ![Targets](reports/lab13/targets.png)
   ![Dashboard](reports/lab13/dashboard.png)
   ![Alert](reports/lab13/alert.png)

   ## Лаб 14 — DORA Metrics + Спринт Ретроспектив
   Репозиторийн git түүхээс DORA-ийн 4 үзүүлэлтийг тооцоолж, багийн ретроспектив хийсэн.
   - Хүснэгт: [`reports/lab14/dora_metrics.xlsx`](reports/lab14/dora_metrics.xlsx)
   - Тайлан + ретроспектив: [`reports/lab14/README.md`](reports/lab14/README.md)
   - Дүгнэлт: Deployment Frequency **Medium** · Lead Time **Elite** · Change Failure Rate **Medium** · Time to Restore **Low**
