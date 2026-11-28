// GERADO AUTOMATICAMENTE a partir de marcas/agilize/identidade/marca.json — NÃO EDITE ESTE ARQUIVO.
// Para mudar: edite marca.json e rode  py sistema\identidade\gerar.py marcas\agilize
// fonte sha256=32b8fd79030481ff48a5a6d2bf6f81a5a1ed43dbeaf757f59265508684cd81ba · gerador 1.1.0 · esquema agilize-studio/marca@1
// MARCA_ESTUDIO = identidade completa; TOKENS = valores planos; MARCA = formato esperado pela skill carrossel-photoshop.
var MARCA_ESTUDIO = {
 "esquema": "agilize-studio/marca@1",
 "marca": {
  "id": "agilize",
  "nome": "AGILIZE",
  "tipo": "propria",
  "handle": "@_grupoagilize",
  "site": "grupoagilize.netlify.app",
  "cta_padrao": "Fale com a AGILIZE",
  "cta_regra": "preferencial, N\u00c3O obrigat\u00f3ria \u2014 cada campanha pode usar outra chamada (decis\u00e3o do dono 2026-11-25)",
  "idioma": "pt-BR"
 },
 "oficial": {
  "_status": "IDENTIDADE OFICIAL PERMANENTE \u2014 muda s\u00f3 com aprova\u00e7\u00e3o do dono. Fontes: site grupoagilize.netlify.app e perfil @_grupoagilize (levantamento 2026-11-20). Space Grotesk e Inter confirmadas como fontes oficiais pelo dono em 2026-11-25.",
  "cores": {
   "preto": {
    "hex": "#0B0B0B",
    "uso": "base escura, fundo do logotipo",
    "origem": "medido na foto de perfil do Instagram (2026-11-20)"
   },
   "laranja": {
    "hex": "#FF6B00",
    "uso": "cor de destaque principal: palavra-chave, ponto da marca, bot\u00f5es",
    "origem": "c\u00f3digo do site (gradiente #FF6B00 \u2192 #FF8C00)"
   },
   "laranja_2": {
    "hex": "#FF8C00",
    "uso": "segunda cor do gradiente; destaque sobre fundo escuro",
    "origem": "c\u00f3digo do site"
   },
   "branco": {
    "hex": "#FFFFFF",
    "uso": "texto principal sobre fundo escuro; wordmark",
    "origem": "site e posts"
   }
  },
  "gradientes": {
   "laranja": {
    "de": "laranja",
    "para": "laranja_2",
    "angulo": 135,
    "origem": "c\u00f3digo do site"
   }
  },
  "tipografia": {
   "titulo": {
    "familia": "Space Grotesk",
    "pesos": [
     700
    ],
    "postscript": {
     "700": "SpaceGrotesk-Bold"
    },
    "origem": "c\u00f3digo do site (t\u00edtulos)"
   },
   "texto": {
    "familia": "Inter",
    "pesos": [
     400,
     500,
     600
    ],
    "postscript": {
     "400": "Inter-Regular",
     "500": "Inter-Medium",
     "600": "Inter-SemiBold"
    },
    "origem": "c\u00f3digo do site (texto)"
   }
  },
  "logotipo": {
   "descricao": "'A' branco em c\u00edrculo preto com seta laranja (foto de perfil)",
   "arquivos": {
    "vetor": null,
    "png_alta": null
   },
   "status": "arquivo oficial PENDENTE (PENDENCIAS P-007) \u2014 s\u00f3 existe a foto de perfil de 150 px",
   "regra": "n\u00e3o redesenhar, n\u00e3o inventar, n\u00e3o ampliar a foto de perfil"
  },
  "assinatura_posts": {
   "descricao": "'AGILIZE' branco + ponto laranja",
   "origem": "observado nos posts do Instagram"
  }
 },
 "padroes": {
  "_status": "REGRAS DE PRODU\u00c7\u00c3O APROVADAS pelo dono (padrao-visual.md 2026-11-20 + QA da R4 2026-11-24). Valem para TODAS as campanhas, qualquer que seja o estilo.",
  "formatos": {
   "feed_retrato": {
    "largura": 1080,
    "altura": 1350,
    "proporcao": "4:5",
    "status": "principal"
   },
   "quadrado": {
    "largura": 1080,
    "altura": 1080,
    "proporcao": "1:1",
    "status": "previsto"
   },
   "stories": {
    "largura": 1080,
    "altura": 1920,
    "proporcao": "9:16",
    "status": "previsto"
   }
  },
  "resolucao_dpi": 72,
  "margens": {
   "segura_px": 96,
   "texto": "nenhum texto fora da margem segura",
   "objetos": "objetos protagonistas podem sangrar al\u00e9m da margem, de prop\u00f3sito"
  },
  "grid": {
   "zona_grade_perfil": {
    "proporcao": "3:4",
    "status": "pendente verifica\u00e7\u00e3o (P-011 / PA-07)"
   }
  },
  "tipografia_minimos_px": {
   "manchete": {
    "min": 90,
    "max": 170
   },
   "destaque": {
    "min": 140,
    "max": 240,
    "nota": "palavra protagonista"
   },
   "apoio": {
    "min": 34,
    "ideal_max": 42,
    "max_linhas": 2
   },
   "rotulo": {
    "min": 18,
    "ideal": 22
   },
   "assinatura": {
    "min": 40
   }
  },
  "presenca_marca": {
   "todos_os_slides": true,
   "min_slides_destaque_medio_alto_pct": 60,
   "limiares_px": {
    "selo": 48,
    "medio": 56,
    "alto": 100
   },
   "formas": [
    "assinatura protagonista",
    "selo de marca",
    "elemento integrado \u00e0 cena"
   ],
   "posicoes_nobres": [
    "topo esquerdo/centro",
    "eixo central",
    "sobre o protagonista",
    "dentro da chamada para a\u00e7\u00e3o"
   ],
   "proibido": "'AGILIZE' pequeno no canto como solu\u00e7\u00e3o padr\u00e3o",
   "hierarquia": "marca forte sem competir com a manchete principal"
  },
  "legibilidade": {
   "verificacao_celular_px": 390,
   "texto_pequeno": "resumir a copy em vez de reduzir a fonte abaixo do m\u00ednimo",
   "uma_ideia_por_slide": true
  },
  "contraste": {
   "_status": "APROVADO pelo dono em 2026-11-25 \u2014 refer\u00eancia m\u00ednima (PA-04)",
   "texto_apoio_min": 4.5,
   "manchete_min": 3.0,
   "manchete_nota": "3:1 vale para manchetes grandes (>= m\u00ednimo de manchete); textos menores seguem 4.5:1"
  },
  "elementos_graficos": {
   "individuais": true,
   "transparencia_real": true,
   "proibido_embutido": [
    "sombra",
    "halo",
    "brilho",
    "contorno"
   ],
   "efeitos": "sempre em camadas separadas no Photoshop/Illustrator",
   "sem_duplicatas": "hash + semelhan\u00e7a visual",
   "ampliacao_max_pct": 100,
   "origem_e_licenca": "registrar antes de usar",
   "metadados_origem": "preservar os metadados de origem das imagens (ex.: credencial C2PA) quando dispon\u00edveis \u2014 n\u00e3o remover em c\u00f3pias de trabalho nem em exporta\u00e7\u00f5es quando o programa permitir (decis\u00e3o 2026-11-25)"
  },
  "iluminacao": {
   "regra": "sombras, contornos de luz e reflexos coerentes com a luz principal definida pela campanha",
   "luz_padrao_se_nao_definida": "alto-esquerda"
  },
  "composicao": {
   "estilo": "campanha publicit\u00e1ria, n\u00e3o apresenta\u00e7\u00e3o",
   "um_destaque_por_bloco": true,
   "slides_seguidos_composicao_diferente": true,
   "enfeites_nao_encostam_em_texto": true,
   "versao_final_sem_marcadores": true
  }
 },
 "campanhas": {
  "_status": "ESCOLHAS CRIATIVAS POR CAMPANHA \u2014 n\u00e3o s\u00e3o obrigat\u00f3rias para campanhas futuras. Cada campanha nova escolhe uma existente ou cria a sua.",
  "v3-campanha-cobre": {
   "status": "aprovada para o piloto 'Seguidores \u00d7 Clientes' (R4 aguardando aprova\u00e7\u00e3o final do dono)",
   "uso_futuro": "opcional \u2014 por decis\u00e3o do dono (2026-11-25, PA-03) permanece ESCOLHA CRIATIVA desta campanha, n\u00e3o padr\u00e3o da marca",
   "cores": {
    "base": {
     "hex": "#2A1205",
     "uso": "fundo (borda escura)",
     "origem": "V3, derivado dos posts reais"
    },
    "luz_1": {
     "hex": "#672706",
     "uso": "luz radial externa",
     "origem": "medido nos posts (~#672706)"
    },
    "luz_2": {
     "hex": "#853509",
     "uso": "luz radial interna",
     "origem": "V3"
    },
    "creme": {
     "hex": "#F3E3D3",
     "uso": "texto de apoio",
     "origem": "V3"
    },
    "cobre_claro": {
     "hex": "#D9A27A",
     "uso": "palavra riscada / secund\u00e1ria",
     "origem": "V3"
    },
    "texto_escuro": {
     "hex": "#1F0A00",
     "uso": "texto sobre laranja (placas, bot\u00e3o)",
     "origem": "V3 R3/R4"
    },
    "lateral_3d": {
     "hex": "#A63F00",
     "uso": "lateral de placas e bot\u00e3o 3D",
     "origem": "V3 R3/R4"
    }
   },
   "tipografia": {
    "display": {
     "familia": "Barlow Condensed",
     "pesos": [
      800,
      900
     ],
     "postscript": {
      "800": "BarlowCondensed-ExtraBold",
      "900": "BarlowCondensed-Black"
     },
     "licenca": "SIL OFL 1.1",
     "nota": "escolha criativa da campanha \u2014 N\u00c3O \u00e9 fonte oficial da AGILIZE (D-006)"
    }
   },
   "efeitos": {
    "grao": {
     "ruido_pct": 11,
     "modo": "overlay",
     "opacidade": 55
    },
    "vinheta": {
     "opacidade": 64,
     "suavizacao_px": 280
    },
    "aneis": {
     "cor": "laranja_2",
     "espessura_px": 2,
     "opacidade_max": 22
    },
    "nevoa_topo": {
     "cor": "laranja_2",
     "opacidade": 14
    }
   },
   "iluminacao": {
    "luz_principal": "alto-esquerda",
    "sombra_direcao": "baixo-direita",
    "origem": "QA da R4 (D-011)"
   },
   "protagonistas": "fotos P&B recortadas e objetos cromados com detalhe laranja; efeitos sempre em camadas",
   "contraste_pares": [
    {
     "texto": "branco",
     "fundo": "base",
     "papel": "manchete"
    },
    {
     "texto": "laranja_2",
     "fundo": "base",
     "papel": "manchete"
    },
    {
     "texto": "creme",
     "fundo": "base",
     "papel": "apoio"
    },
    {
     "texto": "texto_escuro",
     "fundo": "laranja",
     "papel": "apoio"
    },
    {
     "texto": "branco",
     "fundo": "luz_2",
     "papel": "manchete"
    },
    {
     "texto": "laranja_2",
     "fundo": "luz_2",
     "papel": "manchete"
    }
   ]
  },
  "editorial-papel": {
   "status": "P1.3.9 \u00b7 campanha 'Improviso custa caro' (2026-11-27) \u2014 candidata, aguardando aprova\u00e7\u00e3o visual do dono",
   "uso_futuro": "opcional \u2014 escolha criativa DESTA campanha (editorial minimalista), N\u00c3O \u00e9 padr\u00e3o da marca (dono, 2026-11-27)",
   "cores": {
    "papel": {
     "hex": "#F5F2EE",
     "uso": "fundo claro editorial",
     "origem": "neutro provis\u00f3rio 'papel' (PA-05) adotado nesta campanha"
    },
    "tinta": {
     "hex": "#4A4642",
     "uso": "texto de apoio sobre papel (8,4:1)",
     "origem": "P1.3.9, cinza quente derivado do papel"
    },
    "cinza_claro": {
     "hex": "#B8B2AA",
     "uso": "texto de apoio sobre preto (9,4:1)",
     "origem": "P1.3.9, cinza quente derivado do papel"
    }
   },
   "tipografia": {
    "display": {
     "familia": "Space Grotesk",
     "pesos": [
      300
     ],
     "postscript": {
      "300": "SpaceGrotesk-Light"
     },
     "licenca": "SIL OFL 1.1",
     "nota": "peso Light autorizado pelo dono s\u00f3 para esta campanha (2026-11-27); a fonte oficial de t\u00edtulos segue Space Grotesk Bold"
    }
   },
   "efeitos": {},
   "protagonistas": "nenhum objeto 3D: tipografia, fios e formas com prop\u00f3sito",
   "contraste_pares": [
    {
     "texto": "preto",
     "fundo": "papel",
     "papel": "manchete"
    },
    {
     "texto": "tinta",
     "fundo": "papel",
     "papel": "apoio"
    },
    {
     "texto": "papel",
     "fundo": "preto",
     "papel": "manchete"
    },
    {
     "texto": "cinza_claro",
     "fundo": "preto",
     "papel": "apoio"
    },
    {
     "texto": "laranja",
     "fundo": "preto",
     "papel": "manchete"
    },
    {
     "texto": "preto",
     "fundo": "laranja",
     "papel": "apoio"
    }
   ]
  }
 },
 "provisorio": {
  "_status": "EM USO AT\u00c9 DECIS\u00c3O OU ARQUIVO OFICIAL \u2014 substituir quando houver aprova\u00e7\u00e3o.",
  "wordmark": {
   "texto": "AGILIZE",
   "fonte": "titulo",
   "cor": "branco",
   "ponto": {
    "cor": "laranja",
    "raio_relativo": 0.14,
    "espaco_relativo": 0.1
   },
   "substitui": "logotipo oficial (P-007)"
  },
  "neutros": {
   "_decisao": "mantidos PROVIS\u00d3RIOS por decis\u00e3o do dono em 2026-11-25 (PA-05)",
   "papel": {
    "hex": "#F5F2EE",
    "uso": "fundo claro eventual",
    "origem": "escolhido no cadastro 2026-11-20 (n\u00e3o oficial)"
   },
   "grafite": {
    "hex": "#121212",
    "uso": "cinza escuro de apoio",
    "origem": "escolhido no cadastro 2026-11-20 (n\u00e3o oficial)"
   },
   "tinta_2": {
    "hex": "#5A5A5A",
    "uso": "texto secund\u00e1rio sobre claro",
    "origem": "escolhido no cadastro 2026-11-20 (n\u00e3o oficial)"
   },
   "muted": {
    "hex": "#9CA3AF",
    "uso": "texto apagado",
    "origem": "cinza do site (rgb 156,163,175)"
   }
  },
  "compat_carrossel_photoshop": {
   "_nota": "campos que a skill carrossel-photoshop (lib_carrossel.jsx) espera em MARCA; o gerador monta o objeto MARCA a partir daqui + oficial",
   "chrome": "nenhum",
   "papelQuente_campanha": "v3-campanha-cobre.base"
  }
 },
 "pendente_aprovacao": [
  {
   "id": "PA-01",
   "tema": "Logotipo oficial em arquivo (vetor/PNG alta) \u2014 n\u00e3o ser\u00e1 redesenhado",
   "ref": "P-007",
   "status": "aguardando dono"
  },
  {
   "id": "PA-02",
   "tema": "Fontes reais dos posts (t\u00edtulos condensados e apoio arredondado) \u2014 as oficiais seguem Space Grotesk e Inter (2026-11-25)",
   "ref": "P-012",
   "status": "aguardando dono"
  },
  {
   "id": "PA-03",
   "tema": "Estilo V3 'campanha cobre': padr\u00e3o da marca ou s\u00f3 desta campanha?",
   "ref": "D-005",
   "status": "aprovado",
   "decisao": "2026-11-25: permanece escolha criativa de campanha"
  },
  {
   "id": "PA-04",
   "tema": "Limiares de contraste (apoio 4.5:1, manchete grande 3:1)",
   "ref": "padroes.contraste",
   "status": "aprovado",
   "decisao": "2026-11-25: aprovados como refer\u00eancia m\u00ednima"
  },
  {
   "id": "PA-05",
   "tema": "Neutros provis\u00f3rios (papel, grafite, tinta_2) como parte oficial?",
   "ref": "provisorio.neutros",
   "status": "aprovado",
   "decisao": "2026-11-25: permanecem provis\u00f3rios"
  },
  {
   "id": "PA-06",
   "tema": "Pol\u00edtica de r\u00f3tulo 'conte\u00fado de IA' (C2PA) no Instagram \u2014 metadados de origem devem ser preservados quando dispon\u00edveis (2026-11-25)",
   "ref": "P-010",
   "status": "aguardando dono"
  },
  {
   "id": "PA-08",
   "tema": "CTA 'Fale com a AGILIZE'",
   "ref": "P-017",
   "status": "aprovado",
   "decisao": "2026-11-25: preferencial, n\u00e3o obrigat\u00f3ria"
  },
  {
   "id": "PA-07",
   "tema": "Zona segura da grade do perfil (3:4)",
   "ref": "P-011",
   "status": "aguardando dono"
  }
 ]
};
var TOKENS = {
 "cor-preto": "#0B0B0B",
 "cor-laranja": "#FF6B00",
 "cor-laranja-2": "#FF8C00",
 "cor-branco": "#FFFFFF",
 "gradiente-laranja": "linear-gradient(135deg, #FF6B00, #FF8C00)",
 "fonte-titulo": "Space Grotesk",
 "fonte-titulo-ps-700": "SpaceGrotesk-Bold",
 "fonte-texto": "Inter",
 "fonte-texto-ps-400": "Inter-Regular",
 "fonte-texto-ps-500": "Inter-Medium",
 "fonte-texto-ps-600": "Inter-SemiBold",
 "margem-segura": 96,
 "tipo-manchete-min": 90,
 "tipo-manchete-max": 170,
 "tipo-destaque-min": 140,
 "tipo-destaque-max": 240,
 "tipo-apoio-min": 34,
 "tipo-apoio-ideal-max": 42,
 "tipo-apoio-max-linhas": 2,
 "tipo-rotulo-min": 18,
 "tipo-rotulo-ideal": 22,
 "tipo-assinatura-min": 40,
 "marca-limiar-selo": 48,
 "marca-limiar-medio": 56,
 "marca-limiar-alto": 100,
 "marca-min-slides-destaque-pct": 60,
 "celular-verificacao": 390,
 "contraste-apoio-min": 4.5,
 "contraste-manchete-min": 3.0,
 "ampliacao-max-pct": 100,
 "formato-feed-retrato-largura": 1080,
 "formato-feed-retrato-altura": 1350,
 "formato-quadrado-largura": 1080,
 "formato-quadrado-altura": 1080,
 "formato-stories-largura": 1080,
 "formato-stories-altura": 1920,
 "camp-v3-campanha-cobre-cor-base": "#2A1205",
 "camp-v3-campanha-cobre-cor-luz-1": "#672706",
 "camp-v3-campanha-cobre-cor-luz-2": "#853509",
 "camp-v3-campanha-cobre-cor-creme": "#F3E3D3",
 "camp-v3-campanha-cobre-cor-cobre-claro": "#D9A27A",
 "camp-v3-campanha-cobre-cor-texto-escuro": "#1F0A00",
 "camp-v3-campanha-cobre-cor-lateral-3d": "#A63F00",
 "camp-v3-campanha-cobre-fonte-display": "Barlow Condensed",
 "camp-v3-campanha-cobre-fonte-display-ps-800": "BarlowCondensed-ExtraBold",
 "camp-v3-campanha-cobre-fonte-display-ps-900": "BarlowCondensed-Black",
 "camp-editorial-papel-cor-papel": "#F5F2EE",
 "camp-editorial-papel-cor-tinta": "#4A4642",
 "camp-editorial-papel-cor-cinza-claro": "#B8B2AA",
 "camp-editorial-papel-fonte-display": "Space Grotesk",
 "camp-editorial-papel-fonte-display-ps-300": "SpaceGrotesk-Light",
 "prov-cor-papel": "#F5F2EE",
 "prov-cor-grafite": "#121212",
 "prov-cor-tinta-2": "#5A5A5A",
 "prov-cor-muted": "#9CA3AF"
};
var MARCA = {
 "tipo": "propria",
 "nome": "AGILIZE",
 "handle": "@_grupoagilize",
 "cta": "Fale com a AGILIZE",
 "chrome": "nenhum",
 "destaque": "#FF6B00",
 "textoNoDestaque": "#0B0B0B",
 "brilho": [
  "#FF6B00",
  "#FF8C00"
 ],
 "anotacao": "#FF8C00",
 "simbolo": "",
 "logo": "",
 "fonteRegular": [
  "Inter-Regular",
  "Inter",
  "ArialMT"
 ],
 "fonteMedia": [
  "SpaceGrotesk-Bold",
  "Inter-SemiBold",
  "Arial-BoldMT"
 ],
 "papel": "#F5F2EE",
 "papelQuente": "#2A1205",
 "preto": "#0B0B0B",
 "grafite": "#121212",
 "tinta": "#0B0B0B",
 "tinta2": "#5A5A5A",
 "muted": "#9CA3AF"
};
