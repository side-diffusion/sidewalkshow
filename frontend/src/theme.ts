import { createTheme } from "@mui/material/styles";

const theme = createTheme({
  palette: {
    mode: "light",
    primary: {
      main: "#1976D2",      // Material Blue 700
      light: "#42A5F5",
      dark: "#1565C0",
      contrastText: "#FFFFFF",
    },
    secondary: {
      main: "#43A047",      // Material Green 600
      light: "#66BB6A",
      dark: "#2E7D32",
      contrastText: "#FFFFFF",
    },
    background: {
      default: "#F5F7FA",
      paper: "#FFFFFF",
    },
    text: {
      primary: "#212121",
      secondary: "#616161",
    },
  },
  typography: {
    fontFamily: '"Noto Sans KR", "Roboto", "Helvetica", "Arial", sans-serif',
    h4: { fontWeight: 700 },
    h6: { fontWeight: 600 },
    subtitle1: { fontWeight: 500 },
    button: { fontWeight: 600, textTransform: "none" },
  },
  shape: {
    borderRadius: 10,
  },
  components: {
    MuiAppBar: {
      styleOverrides: {
        root: {
          backgroundImage: "linear-gradient(135deg, #1565C0 0%, #1976D2 60%, #1E88E5 100%)",
          boxShadow: "0 2px 8px rgba(25, 118, 210, 0.4)",
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          boxShadow: "0 2px 12px rgba(0,0,0,0.08)",
          "&:hover": { boxShadow: "0 4px 20px rgba(0,0,0,0.12)" },
          transition: "box-shadow 0.25s ease",
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        containedPrimary: {
          background: "linear-gradient(135deg, #1565C0, #1976D2)",
          "&:hover": { background: "linear-gradient(135deg, #1976D2, #1E88E5)" },
        },
        containedSecondary: {
          background: "linear-gradient(135deg, #2E7D32, #43A047)",
          "&:hover": { background: "linear-gradient(135deg, #43A047, #66BB6A)" },
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: { fontWeight: 600 },
      },
    },
    MuiLinearProgress: {
      styleOverrides: {
        root: { borderRadius: 4, height: 6 },
      },
    },
    MuiDataGrid: {
      styleOverrides: {
        root: {
          border: "none",
          "& .MuiDataGrid-columnHeaders": {
            backgroundColor: "#E3F2FD",
            fontWeight: 700,
            fontSize: "0.85rem",
          },
          "& .MuiDataGrid-row:hover": {
            backgroundColor: "#F5F5F5",
            cursor: "pointer",
          },
        },
      },
    },
  },
});

export default theme;
