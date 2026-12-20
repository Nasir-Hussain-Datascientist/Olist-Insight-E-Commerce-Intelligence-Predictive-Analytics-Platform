// Power Query (M) - BI_Forecast
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_Forecast.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"week", type date}, {"target", type text}, {"value", type number}, {"series_type", type text}, {"method", type text}, {"lo80", type number}, {"hi80", type number}, {"lo95", type number}, {"hi95", type number}}, "en-US")
in
    Typed
