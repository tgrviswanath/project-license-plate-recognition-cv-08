import React from "react";
import { AppBar, Toolbar, Typography } from "@mui/material";
import DirectionsCarIcon from "@mui/icons-material/DirectionsCar";

export default function Header() {
  return (
    <AppBar position="static" color="primary">
      <Toolbar>
        <DirectionsCarIcon sx={{ mr: 1 }} />
        <Typography variant="h6" fontWeight="bold">
          License Plate Recognition
        </Typography>
      </Toolbar>
    </AppBar>
  );
}
