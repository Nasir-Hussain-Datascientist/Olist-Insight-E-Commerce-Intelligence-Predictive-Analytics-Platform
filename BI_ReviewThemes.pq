// Power Query (M) - BI_ReviewThemes
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_ReviewThemes.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"theme", type text}, {"pct_in_group", type number}, {"pct_in_other", type number}, {"reviews_in_group", Int64.Type}, {"ratio", type number}, {"kind", type text}}, "en-US")
in
    Typed
