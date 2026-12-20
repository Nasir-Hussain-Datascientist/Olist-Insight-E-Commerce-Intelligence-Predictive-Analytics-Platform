// Power Query (M) - BI_ForecastMetrics
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_ForecastMetrics.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"method", type text}, {"h", Int64.Type}, {"n", type number}, {"MAE", type number}, {"RMSE", type number}, {"MAPE_pct", type number}, {"bias", type number}, {"bias_pct", type number}, {"target", type text}}, "en-US")
in
    Typed
