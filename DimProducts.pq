// Power Query (M) - DimProducts
// Requires a text parameter named DataFolder, e.g. "C:\\path\\to\\olist\\dashboards\\powerbi\\data\\"  (trailing backslash)
let
    Source   = Csv.Document(File.Contents(DataFolder & "DimProducts.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed    = Table.TransformColumnTypes(Promoted, {{"product_id", type text}, {"category_pt", type text}, {"category_en", type text}, {"name_length", type number}, {"description_length", type number}, {"photos_qty", type number}, {"weight_g", type number}, {"length_cm", type number}, {"height_cm", type number}, {"width_cm", type number}, {"volume_cm3", type number}}, "en-US")
in
    Typed
