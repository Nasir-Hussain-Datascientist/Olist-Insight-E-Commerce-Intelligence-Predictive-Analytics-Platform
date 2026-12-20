// Power Query (M) - BI_DeliveryPredictions
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_DeliveryPredictions.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"order_id", type text}, {"purchase_ts", type datetime}, {"customer_state", type text}, {"seller_state", type text}, {"actual_late", type number}, {"split", type text}, {"late_probability", type number}, {"predicted_late", Int64.Type}, {"risk_band", type text}, {"prediction_point", type text}}, "en-US")
in
    Typed
