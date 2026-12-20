// Power Query (M) - BI_SentimentByScore
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_SentimentByScore.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"review_score", Int64.Type}, {"reviews", Int64.Type}, {"mean_lexicon_score", type number}, {"pct_lexicon_negative", type number}, {"pct_lexicon_positive", type number}, {"mean_model_p_negative", type number}}, "en-US")
in
    Typed
