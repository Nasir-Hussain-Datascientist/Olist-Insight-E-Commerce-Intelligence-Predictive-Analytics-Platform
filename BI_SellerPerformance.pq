// Power Query (M) - BI_SellerPerformance
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_SellerPerformance.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"seller_id", type text}, {"seller_state", type text}, {"orders", Int64.Type}, {"revenue", type number}, {"items", Int64.Type}, {"reviewed_orders", Int64.Type}, {"avg_review", type number}, {"delivered_orders", Int64.Type}, {"late_rate", type number}, {"avg_delivery_days", type number}, {"avg_days_to_carrier", type number}}, "en-US")
in
    Typed
