/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#ecfdf5",
          100: "#d1fae5",
          600: "#059669",
          700: "#047857",
        },
        wa: {
          bg: "#efeae2",
          bgDark: "#0b141a",
          out: "#d9fdd3",
          outDark: "#005c4b",
          in: "#ffffff",
          inDark: "#202c33",
          header: "#075e54",
          headerDark: "#202c33",
        },
      },
    },
  },
  plugins: [],
};
