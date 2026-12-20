// Power Query (M) - BI_ReviewSentiment
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "BI_ReviewSentiment.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"order_id", type text}, {"review_score", Int64.Type}, {"creation_ts", type datetime}, {"proxy", type text}, {"lex_score", Int64.Type}, {"lex_label", type text}, {"p_negative", type number}, {"model_split", type text}, {"theme_not_received_still_waiting", Int64.Type}, {"theme_late_slow_delivery", Int64.Type}, {"theme_wrong_different_item", Int64.Type}, {"theme_defective_damaged", Int64.Type}, {"theme_incomplete_partial_delivery", Int64.Type}, {"theme_seller_customer_service", Int64.Type}, {"theme_refund_cancellation_return", Int64.Type}, {"theme_poor_quality_misdescribed", Int64.Type}, {"theme_packaging", Int64.Type}}, "en-US")
in
    Typed
