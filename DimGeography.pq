// Power Query (M) - DimGeography
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "DimGeography.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"zip_code_prefix", Int64.Type}, {"latitude", type number}, {"longitude", type number}, {"city", type text}, {"state", type text}, {"n_source_points", Int64.Type}}, "en-US")
in
    Typed
