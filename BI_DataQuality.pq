// Power Query (M) - BI_DataQuality
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_DataQuality.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"check", type text}, {"table", type text}, {"records_examined", Int64.Type}, {"failures", Int64.Type}, {"failure_pct", type number}, {"severity", type text}, {"resolution", type text}, {"remaining_limitations", type text}}, "en-US")
in
    Typed
