CREATE TABLE products (
    id BIGINT PRIMARY KEY,
    asin VARCHAR(20) UNIQUE NOT NULL,
    title TEXT,
    product_group VARCHAR(100),
    salesrank BIGINT
);

CREATE TABLE categories (
    id SERIAL PRIMARY KEY,
    category_path TEXT UNIQUE NOT NULL,
    main_category VARCHAR(255),
    sub_category VARCHAR(255),
    leaf_category VARCHAR(255)
);

CREATE TABLE product_categories (
    product_id BIGINT NOT NULL,
    category_id INT NOT NULL,
    PRIMARY KEY (product_id, category_id),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE
);

CREATE TABLE product_links (
    product_id BIGINT NOT NULL,
    similar_product_asin VARCHAR(20) NOT NULL,
    PRIMARY KEY (product_id, similar_product_asin),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE INDEX idx_products_asin ON products(asin);
CREATE INDEX idx_products_group ON products(product_group);
CREATE INDEX idx_categories_main ON categories(main_category);
CREATE INDEX idx_categories_leaf ON categories(leaf_category);
CREATE INDEX idx_product_links_product_id ON product_links(product_id);
CREATE INDEX idx_product_links_similar_asin ON product_links(similar_product_asin);