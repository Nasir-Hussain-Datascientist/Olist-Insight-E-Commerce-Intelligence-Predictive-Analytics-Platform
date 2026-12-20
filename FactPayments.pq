// Power Query (M) - FactPayments
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "FactPayments.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"order_id", type text}, {"payment_sequential", Int64.Type}, {"payment_type", type text}, {"payment_installments", Int64.Type}, {"payment_value", type number}, {"purchase_date_key", Int64.Type}, {"is_revenue_order", Int64.Type}}, "en-US")
in
    Typed
