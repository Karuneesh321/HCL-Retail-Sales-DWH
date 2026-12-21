USE retail_sales_dwh;

CREATE TABLE IF NOT EXISTS dim_customer (
  customer_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  customer_id VARCHAR(20) NOT NULL,
  customer_name VARCHAR(100) NOT NULL,
  email VARCHAR(254) NULL,
  city VARCHAR(100), state VARCHAR(100), registration_date DATE,
  PRIMARY KEY (customer_key), UNIQUE KEY uq_dim_customer_id (customer_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_product (
  product_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  product_id VARCHAR(20) NOT NULL,
  product_name VARCHAR(150) NOT NULL,
  category VARCHAR(100), unit_price DECIMAL(14,2), supplier_name VARCHAR(100),
  PRIMARY KEY (product_key), UNIQUE KEY uq_dim_product_id (product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_store (
  store_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  store_id VARCHAR(20) NOT NULL,
  store_name VARCHAR(150) NOT NULL,
  city VARCHAR(100), state VARCHAR(100), store_manager VARCHAR(100),
  PRIMARY KEY (store_key), UNIQUE KEY uq_dim_store_id (store_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS dim_date (
  date_key INT UNSIGNED NOT NULL,
  full_date DATE NOT NULL,
  day_number TINYINT UNSIGNED NOT NULL,
  month_number TINYINT UNSIGNED NOT NULL,
  month_name VARCHAR(12) NOT NULL,
  quarter_number TINYINT UNSIGNED NOT NULL,
  year_number SMALLINT UNSIGNED NOT NULL,
  day_name VARCHAR(12) NOT NULL,
  PRIMARY KEY (date_key), UNIQUE KEY uq_dim_date_full_date (full_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS fact_sales (
  sales_key BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  transaction_id VARCHAR(30) NOT NULL,
  customer_key BIGINT UNSIGNED NOT NULL,
  product_key BIGINT UNSIGNED NOT NULL,
  store_key BIGINT UNSIGNED NOT NULL,
  date_key INT UNSIGNED NOT NULL,
  quantity INT UNSIGNED NOT NULL,
  unit_price DECIMAL(14,2) NOT NULL,
  discount DECIMAL(14,2) NOT NULL,
  gross_sales DECIMAL(16,2) NOT NULL,
  net_sales DECIMAL(16,2) NOT NULL,
  payment_mode VARCHAR(50),
  PRIMARY KEY (sales_key),
  UNIQUE KEY uq_fact_transaction_product (transaction_id, product_key),
  KEY ix_fact_customer (customer_key), KEY ix_fact_store (store_key), KEY ix_fact_date (date_key),
  CONSTRAINT fk_fact_customer FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
  CONSTRAINT fk_fact_product FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
  CONSTRAINT fk_fact_store FOREIGN KEY (store_key) REFERENCES dim_store(store_key),
  CONSTRAINT fk_fact_date FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
) ENGINE=InnoDB;
