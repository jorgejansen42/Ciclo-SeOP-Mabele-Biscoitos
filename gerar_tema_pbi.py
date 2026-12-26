import json
from pathlib import Path

pasta_projeto = Path(__file__).resolve().parent

tema_universal = {
    "name": "Visual Padrão Projetos - Neon Dark",
    "dataColors": [
        "#00F3FF", "#FBBF24", "#FF2A6D", "#34D399",
        "#38BDF8", "#FB923C", "#A78BFA", "#2DD4BF"
    ],
    "background": "#090D16",
    "foreground": "#FFFFFF",
    "tableAccent": "#00F3FF",
    "good": "#34D399",
    "neutral": "#FBBF24",
    "bad": "#FF2A6D",
    "textClasses": {
        "callout": {"fontSize": 28, "fontFace": "Segoe UI Bold", "color": "#FFFFFF"},
        "title": {"fontSize": 13, "fontFace": "Segoe UI Semibold", "color": "#FFFFFF"},
        "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": "#94A3B8"},
        "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": "#E2E8F0"}
    },
    "visualStyles": {
        "*": {
            "*": {
                "background": [{"show": True, "color": {"solid": {"color": "#0F172A"}}, "transparency": 0}],
                "border": [{"show": True, "color": {"solid": {"color": "#1E293B"}}, "radius": 12}],
                "title": [{"show": True, "fontColor": {"solid": {"color": "#FFFFFF"}}, "fontSize": 12, "fontFamily": "Segoe UI Semibold"}]
            }
        },
        "page": {
            "*": {
                "background": [{"color": {"solid": {"color": "#090D16"}}, "transparency": 0}],
                "outspace": [{"color": {"solid": {"color": "#090D16"}}, "transparency": 0}]
            }
        },
        "slicer": {
            "*": {
                "items": [{
                    "fontColor": {"solid": {"color": "#FFFFFF"}},
                    "background": {"solid": {"color": "#1E293B"}},
                    "outlineColor": {"solid": {"color": "#00F3FF"}},
                    "outlineWeight": 1
                }]
            }
        },
        "map": {
            "*": {
                "mapStyles": [{"mapTheme": "canvasDark"}]
            }
        },
        "tableEx": {
            "*": {
                "grid": [{"gridVertical": False, "gridHorizontal": True, "gridHorizontalColor": {"solid": {"color": "#1E293B"}}, "rowPadding": 6}],
                "columnHeaders": [{"fontColor": {"solid": {"color": "#00F3FF"}}, "backColor": {"solid": {"color": "#090D16"}}, "fontSize": 11, "fontFamily": "Segoe UI Semibold"}],
                "values": [{
                    "fontColorPrimary": {"solid": {"color": "#F8FAFC"}},
                    "backColorPrimary": {"solid": {"color": "#0F172A"}},
                    "fontColorSecondary": {"solid": {"color": "#E2E8F0"}},
                    "backColorSecondary": {"solid": {"color": "#131C31"}},
                    "fontSize": 10,
                    "wordWrap": True
                }]
            }
        }
    }
}

arquivo_tema = pasta_projeto / "visual_padrao_projetos.json"
with open(arquivo_tema, "w", encoding="utf-8") as f:
    json.dump(tema_universal, f, ensure_ascii=False, indent=2)

print(f"Tema universal gerado com sucesso em: {arquivo_tema}")