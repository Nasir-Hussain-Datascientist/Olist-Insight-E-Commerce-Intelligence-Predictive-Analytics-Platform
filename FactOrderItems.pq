// Power Query (M) - FactOrderItems
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "FactOrderItems.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"order_id", type text}, {"order_item_id", Int64.Type}, {"product_id", type text}, {"seller_id", type text}, {"purchase_date_key", Int64.Type}, {"shipping_limit_ts", type datetime}, {"price", type number}, {"freight_value", type number}, {"is_revenue_order", Int64.Type}, {"customer_state", type text}}, "en-US")
in
    Typed
