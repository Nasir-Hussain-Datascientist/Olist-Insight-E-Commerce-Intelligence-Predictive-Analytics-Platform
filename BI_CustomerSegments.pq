// Power Query (M) - BI_CustomerSegments
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_CustomerSegments.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"customer_unique_id", type text}, {"recency_days", Int64.Type}, {"frequency", Int64.Type}, {"monetary", type number}, {"tenure_days", Int64.Type}, {"R", Int64.Type}, {"F", Int64.Type}, {"M", Int64.Type}, {"cluster", Int64.Type}, {"segment", type text}, {"is_inactive_180d", Int64.Type}}, "en-US")
in
    Typed
