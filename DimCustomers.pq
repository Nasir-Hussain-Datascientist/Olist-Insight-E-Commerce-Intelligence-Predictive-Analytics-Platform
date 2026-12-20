// Power Query (M) - DimCustomers
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "DimCustomers.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"customer_unique_id", type text}, {"zip_code_prefix", type number}, {"city", type text}, {"state", type text}, {"first_purchase_ts", type datetime}, {"last_purchase_ts", type datetime}, {"n_orders_all_status", Int64.Type}}, "en-US")
in
    Typed
