// Power Query (M) - BI_ModelMetrics
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_ModelMetrics.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"task", type text}, {"model", type text}, {"split", type text}, {"operating_point", type text}, {"threshold", type number}, {"precision", type number}, {"recall", type number}, {"f1", type number}, {"roc_auc", type number}, {"pr_auc", type number}, {"base_rate", type number}, {"tn", Int64.Type}, {"fp", Int64.Type}, {"fn", Int64.Type}, {"tp", Int64.Type}, {"top_decile_capture", type number}, {"top_decile_precision", type number}}, "en-US")
in
    Typed
