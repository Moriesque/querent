-- Richer store data: regions, payments, shipping, promotions and reviews,
-- with patterns worth asking about (QRIS growth, slower delivery outside Java, a 12.12 spike, Ramadan).
-- Deterministic like 02_seed.sql. Run after it.
SELECT setseed(0.17);

CREATE TABLE shop.regions (
  city     text PRIMARY KEY,
  province text NOT NULL,
  island   text NOT NULL
);
INSERT INTO shop.regions VALUES
 ('Jakarta','DKI Jakarta','Jawa'), ('Surabaya','Jawa Timur','Jawa'), ('Bandung','Jawa Barat','Jawa'),
 ('Semarang','Jawa Tengah','Jawa'), ('Yogyakarta','DI Yogyakarta','Jawa'), ('Medan','Sumatera Utara','Sumatera'),
 ('Makassar','Sulawesi Selatan','Sulawesi'), ('Denpasar','Bali','Bali');

CREATE TABLE shop.promotions (
  promo_id     serial PRIMARY KEY,
  code         text UNIQUE NOT NULL,
  name         text NOT NULL,
  discount_pct int NOT NULL CHECK (discount_pct BETWEEN 1 AND 90),
  starts_on    date NOT NULL,
  ends_on      date NOT NULL
);
INSERT INTO shop.promotions (code, name, discount_pct, starts_on, ends_on) VALUES
 ('HARBOL12','Harbolnas 12.12', 20, '2025-12-10', '2025-12-12'),
 ('RAMADAN26','Ramadan Hemat', 10, '2026-02-18', '2026-03-19'),
 ('GAJIAN','Promo Gajian', 5, '2026-06-25', '2026-06-30'),
 ('MERDEKA','17 Agustus', 17, '2026-08-15', '2026-08-17'),
 ('HARBOL11','Harbolnas 11.11', 11, '2026-11-09', '2026-11-11');

-- Extra orders during the big campaigns, so the spikes are real in the data.
WITH extra AS (
  SELECT d::date AS order_date, n FROM (VALUES ('2025-12-10',120),('2025-12-11',150),('2025-12-12',260)) v(d, n)
  UNION ALL
  SELECT gs::date, 18 FROM generate_series('2026-02-18'::date, '2026-03-19'::date, '1 day') gs
  UNION ALL
  SELECT d::date, n FROM (VALUES ('2026-11-09',70),('2026-11-10',80),('2026-11-11',140)) v(d, n)
)
INSERT INTO shop.orders (customer_id, order_date, status)
SELECT 1 + floor(random()*1200)::int, e.order_date,
       CASE WHEN random() < 0.92 THEN 'completed' WHEN random() < 0.6 THEN 'cancelled' ELSE 'returned' END
FROM extra e, generate_series(1, e.n);

INSERT INTO shop.order_items (order_id, product_id, quantity, unit_price)
SELECT DISTINCT ON (o.order_id, p.pid) o.order_id, p.pid, 1 + floor(random()*4)::int, pr.price
FROM shop.orders o
CROSS JOIN LATERAL (SELECT 1 + floor(random()*18)::int AS pid FROM generate_series(1, 1 + (o.order_id % 3))) p
JOIN shop.products pr ON pr.product_id = p.pid
WHERE NOT EXISTS (SELECT 1 FROM shop.order_items x WHERE x.order_id = o.order_id);

CREATE TABLE shop.order_promotions (
  order_id int PRIMARY KEY REFERENCES shop.orders,
  promo_id int NOT NULL REFERENCES shop.promotions
);
INSERT INTO shop.order_promotions
SELECT o.order_id, p.promo_id FROM shop.orders o
JOIN shop.promotions p ON o.order_date BETWEEN p.starts_on AND p.ends_on
WHERE random() < 0.7;

-- QRIS grows over time, COD shrinks.
CREATE TABLE shop.payments (
  order_id int PRIMARY KEY REFERENCES shop.orders,
  method   text NOT NULL CHECK (method IN ('QRIS','Virtual Account','E-Wallet','Kartu Kredit','COD')),
  paid_at  date
);
INSERT INTO shop.payments
SELECT o.order_id,
  CASE WHEN r < 0.10 + t*0.30 THEN 'QRIS'
       WHEN r < 0.40 + t*0.15 THEN 'E-Wallet'
       WHEN r < 0.70 + t*0.05 THEN 'Virtual Account'
       WHEN r < 0.80 + t*0.05 THEN 'Kartu Kredit'
       ELSE 'COD' END,
  CASE WHEN o.status = 'cancelled' THEN NULL ELSE o.order_date END
FROM (SELECT order_id, order_date, status, random() AS r,
             (order_date - date '2025-06-01')::numeric / 540 AS t FROM shop.orders) o;

-- Delivery is slower outside Java, and slower again during 12.12.
CREATE TABLE shop.shipments (
  order_id       int PRIMARY KEY REFERENCES shop.orders,
  courier        text NOT NULL CHECK (courier IN ('JNE','J&T','SiCepat','AnterAja')),
  shipped_on     date NOT NULL,
  delivered_on   date
);
INSERT INTO shop.shipments
SELECT o.order_id, k.courier, o.order_date + 1,
  CASE WHEN o.status = 'completed' THEN o.order_date + 1 + greatest(1, round(
         k.base + CASE r.island WHEN 'Jawa' THEN 0 WHEN 'Bali' THEN 1.5 WHEN 'Sumatera' THEN 2.2 ELSE 3.2 END
         + CASE WHEN o.order_date BETWEEN '2025-12-10' AND '2025-12-15' THEN 1.5 ELSE 0 END
         + random()*2 - 1)::int) END
FROM shop.orders o
JOIN shop.customers c USING (customer_id)
JOIN shop.regions r USING (city)
CROSS JOIN LATERAL (
  SELECT (ARRAY['JNE','J&T','SiCepat','AnterAja'])[1 + floor(random()*4)::int] AS courier
) pick
JOIN (VALUES ('JNE',2.4), ('J&T',2.0), ('SiCepat',1.7), ('AnterAja',2.8)) k(courier, base) ON k.courier = pick.courier
WHERE o.status <> 'cancelled';

-- Most buyers do not review; quality differs by product.
CREATE TABLE shop.reviews (
  order_id   int NOT NULL REFERENCES shop.orders,
  product_id int NOT NULL REFERENCES shop.products,
  rating     int NOT NULL CHECK (rating BETWEEN 1 AND 5),
  PRIMARY KEY (order_id, product_id)
);
INSERT INTO shop.reviews
SELECT oi.order_id, oi.product_id,
  least(5, greatest(1, round(4.3 - CASE WHEN oi.product_id IN (6, 14) THEN 1.3 ELSE 0 END
                              - CASE WHEN o.status = 'returned' THEN 1.8 ELSE 0 END + random()*1.4 - 0.7)::int))
FROM shop.order_items oi JOIN shop.orders o USING (order_id)
WHERE o.status <> 'cancelled' AND random() < 0.35;

GRANT SELECT ON ALL TABLES IN SCHEMA shop TO reader;
