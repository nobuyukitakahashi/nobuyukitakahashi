var qf = new File("C:/Users/nobuy/OneDrive/My Documents/クライアント別/飯田ケーブルテレビ_ICTV_cvn/光キャストビジョンコンサート/QRコード/QR_368068_cmyk.ai");
var qd = app.open(qf);
var info = "items=" + qd.pageItems.length + ", paths=" + qd.pathItems.length + ", compounds=" + qd.compoundPathItems.length + ", rasters=" + qd.rasterItems.length + ", bounds=" + qd.pageItems[0].geometricBounds;
qd.close(SaveOptions.DONOTSAVECHANGES);
return info;