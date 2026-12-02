-- Demo dataset: a fictional online store. All data is generated, not real.
CREATE SCHEMA IF NOT EXISTS shop;

CREATE TABLE shop.customers (
  customer_id  serial PRIMARY KEY,
  city         text NOT NULL,
  signup_date  date NOT NULL
);

CREATE TABLE shop.products (
  product_id serial PRIMARY KEY,
  name       text NOT NULL,
  category   text NOT NULL,
  price      numeric(12,0) NOT NULL  -- rupiah
);

CREATE TABLE shop.orders (
  order_id    serial PRIMARY KEY,
  customer_id int NOT NULL REFERENCES shop.customers,
  order_date  date NOT NULL,
  status      text NOT NULL CHECK (status IN ('completed','cancelled','returned'))
);

CREATE TABLE shop.order_items (
  order_id   int NOT NULL REFERENCES shop.orders,
  product_id int NOT NULL REFERENCES shop.products,
  quantity   int NOT NULL CHECK (quantity > 0),
  unit_price numeric(12,0) NOT NULL,
  PRIMARY KEY (order_id, product_id)
);

-- App tables (not visible to the model's read-only role)
CREATE SCHEMA IF NOT EXISTS app;

CREATE TABLE app.request_log (
  id          bigserial PRIMARY KEY,
  client_key  text NOT NULL,           -- hashed IP, never the raw address
  created_at  timestamptz NOT NULL DEFAULT now(),
  question    text NOT NULL,
  sql_text    text,
  ok          boolean NOT NULL,
  error       text,
  latency_ms  int,
  input_tokens  int,
  output_tokens int
);
CREATE INDEX ON app.request_log (client_key, created_at);
CREATE INDEX ON app.request_log (created_at);
