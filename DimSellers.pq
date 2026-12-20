// Power Query (M) - DimSellers
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "DimSellers.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"seller_id", type text}, {"zip_code_prefix", type number}, {"city", type text}, {"state", type text}}, "en-US")
in
    Typed
