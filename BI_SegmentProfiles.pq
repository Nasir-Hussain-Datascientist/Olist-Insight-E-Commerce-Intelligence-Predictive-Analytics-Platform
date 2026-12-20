// Power Query (M) - BI_SegmentProfiles
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_SegmentProfiles.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"cluster", Int64.Type}, {"customers", Int64.Type}, {"recency_days_median", type number}, {"frequency_mean", type number}, {"monetary_median", type number}, {"monetary_mean", type number}, {"revenue", type number}, {"customer_pct", type number}, {"revenue_pct", type number}, {"segment", type text}, {"strategy", type text}}, "en-US")
in
    Typed
