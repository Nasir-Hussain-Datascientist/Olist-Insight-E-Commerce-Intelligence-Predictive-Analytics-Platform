// Power Query (M) - FactReviews
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "FactReviews.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"review_id", type text}, {"order_id", type text}, {"review_score", Int64.Type}, {"has_comment", Int64.Type}, {"comment_length", Int64.Type}, {"creation_date_key", Int64.Type}, {"creation_ts", type datetime}, {"answer_ts", type datetime}, {"is_latest_for_order", Int64.Type}}, "en-US")
in
    Typed
