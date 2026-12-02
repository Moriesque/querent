-- Deterministic synthetic data so evals give the same answers every run.
SELECT setseed(0.42);

INSERT INTO shop.products (name, category, price) VALUES
 ('Kopi Susu 1L','Minuman',38000), ('Teh Melati 500ml','Minuman',12000),
 ('Air Mineral 600ml','Minuman',5000), ('Jus Jeruk 1L','Minuman',27000),
 ('Keripik Singkong','Makanan Ringan',15000), ('Cokelat Batang','Makanan Ringan',22000),
 ('Biskuit Kelapa','Makanan Ringan',11000), ('Kacang Mete 250g','Makanan Ringan',64000),
 ('Beras 5kg','Sembako',78000), ('Minyak Goreng 2L','Sembako',36000),
 ('Gula Pasir 1kg','Sembako',17500), ('Telur 1kg','Sembako',29000),
 ('Sabun Mandi','Perawatan',9000), ('Sampo 340ml','Perawatan',32000),
 ('Pasta Gigi','Perawatan',14000), ('Deterjen 1kg','Rumah Tangga',25000),
 ('Tisu Gulung 4pk','Rumah Tangga',21000), ('Sabun Cuci Piring','Rumah Tangga',16000);

INSERT INTO shop.customers (city, signup_date)
SELECT (ARRAY['Jakarta','Surabaya','Bandung','Medan','Semarang','Makassar','Denpasar','Yogyakarta'])[1 + floor(random()*8)::int],
       date '2025-01-01' + floor(random()*500)::int
FROM generate_series(1, 1200);

INSERT INTO shop.orders (customer_id, order_date, status)
SELECT 1 + floor(random()*1200)::int,
       date '2025-06-01' + floor(random()*540)::int,
       CASE WHEN random() < 0.90 THEN 'completed' WHEN random() < 0.6 THEN 'cancelled' ELSE 'returned' END
FROM generate_series(1, 9000);

INSERT INTO shop.order_items (order_id, product_id, quantity, unit_price)
SELECT DISTINCT ON (o.order_id, p.pid) o.order_id, p.pid, 1 + floor(random()*4)::int, pr.price
FROM shop.orders o
CROSS JOIN LATERAL (SELECT 1 + floor(random()*18)::int AS pid FROM generate_series(1, 1 + (o.order_id % 3))) p
JOIN shop.products pr ON pr.product_id = p.pid;

-- Read-only role for model-generated SQL
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'reader') THEN
    CREATE ROLE reader LOGIN PASSWORD 'reader_local_only';
  END IF;
END $$;
GRANT USAGE ON SCHEMA shop TO reader;
GRANT SELECT ON ALL TABLES IN SCHEMA shop TO reader;
REVOKE ALL ON SCHEMA app FROM reader;
ALTER ROLE reader SET statement_timeout = '3s';
ALTER ROLE reader SET default_transaction_read_only = on;
