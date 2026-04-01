import React, { useState, useRef } from "react";
import {
  Box, CircularProgress, Alert, Typography, Paper,
  Chip, Grid, Divider, LinearProgress, Card, CardContent,
} from "@mui/material";
import UploadFileIcon from "@mui/icons-material/UploadFile";
import DirectionsCarIcon from "@mui/icons-material/DirectionsCar";
import { recognizePlate } from "../services/lprApi";

export default function LPRPage() {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const fileRef = useRef();

  const handleFile = async (file) => {
    if (!file) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const r = await recognizePlate(fd);
      setResult(r.data);
    } catch (e) {
      setError(e.response?.data?.detail || "Recognition failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box>
      {/* Drop zone */}
      <Paper
        variant="outlined"
        onClick={() => fileRef.current.click()}
        onDrop={(e) => { e.preventDefault(); handleFile(e.dataTransfer.files[0]); }}
        onDragOver={(e) => e.preventDefault()}
        sx={{ p: 3, mb: 2, textAlign: "center", cursor: "pointer", borderStyle: "dashed", "&:hover": { bgcolor: "action.hover" } }}
      >
        <input ref={fileRef} type="file" hidden accept=".jpg,.jpeg,.png,.bmp,.webp"
          onChange={(e) => handleFile(e.target.files[0])} />
        {loading
          ? <Box><CircularProgress size={28} sx={{ mb: 1 }} /><Typography color="text.secondary">Recognizing plates…</Typography></Box>
          : <Box sx={{ display: "flex", alignItems: "center", justifyContent: "center", gap: 1 }}>
              <UploadFileIcon color="action" />
              <Typography color="text.secondary">
                Drag & drop or click — upload a vehicle / traffic photo
              </Typography>
            </Box>
        }
      </Paper>

      {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}

      {result && (
        <Box>
          {/* Stats */}
          <Box sx={{ display: "flex", gap: 1.5, mb: 2, flexWrap: "wrap" }}>
            <Chip icon={<DirectionsCarIcon />}
              label={`${result.vehicle_count} vehicle${result.vehicle_count !== 1 ? "s" : ""}`}
              color="primary" />
            <Chip label={`${result.plate_count} plate${result.plate_count !== 1 ? "s" : ""} found`}
              color={result.plate_count > 0 ? "success" : "default"} />
            <Chip label={`${result.image_width} × ${result.image_height} px`}
              variant="outlined" size="small" />
          </Box>

          {/* Annotated image */}
          <Paper variant="outlined" sx={{ p: 1, mb: 2 }}>
            <img src={`data:image/jpeg;base64,${result.annotated_image}`}
              alt="annotated" style={{ width: "100%", borderRadius: 4 }} />
          </Paper>

          {/* Plate results */}
          {result.plates.length > 0 && (
            <>
              <Divider sx={{ mb: 2 }} />
              <Typography variant="subtitle1" fontWeight="bold" gutterBottom>
                Recognized Plates
              </Typography>
              <Grid container spacing={2}>
                {result.plates.map((p, i) => (
                  <Grid item xs={12} sm={6} md={4} key={i}>
                    <Card variant="outlined">
                      <CardContent>
                        {/* Plate crop */}
                        <Box sx={{ textAlign: "center", mb: 1.5 }}>
                          <img src={`data:image/jpeg;base64,${p.plate_crop}`}
                            alt="plate crop"
                            style={{ maxWidth: "100%", maxHeight: 60, borderRadius: 4,
                                     border: "2px solid #1976d2" }} />
                        </Box>

                        {/* Plate text */}
                        <Typography variant="h5" fontWeight="bold" textAlign="center"
                          color="primary" letterSpacing={3} gutterBottom>
                          {p.plate_text || "—"}
                        </Typography>

                        <Box sx={{ display: "flex", gap: 0.5, flexWrap: "wrap", justifyContent: "center", mb: 1 }}>
                          <Chip label={p.vehicle_label} size="small" variant="outlined" />
                          <Chip label={`OCR: ${p.ocr_confidence}%`} size="small"
                            color={p.ocr_confidence >= 70 ? "success" : p.ocr_confidence >= 40 ? "warning" : "error"} />
                        </Box>

                        <LinearProgress variant="determinate" value={p.ocr_confidence}
                          color={p.ocr_confidence >= 70 ? "success" : p.ocr_confidence >= 40 ? "warning" : "error"}
                          sx={{ height: 6, borderRadius: 3 }} />

                        {p.raw_text && p.raw_text !== p.plate_text && (
                          <Typography variant="caption" color="text.secondary" display="block" sx={{ mt: 0.5 }}>
                            Raw: {p.raw_text}
                          </Typography>
                        )}
                      </CardContent>
                    </Card>
                  </Grid>
                ))}
              </Grid>
            </>
          )}

          {result.plate_count === 0 && (
            <Alert severity="info" sx={{ mt: 1 }}>
              No license plates detected. Try a clearer photo with visible plates.
            </Alert>
          )}
        </Box>
      )}
    </Box>
  );
}
