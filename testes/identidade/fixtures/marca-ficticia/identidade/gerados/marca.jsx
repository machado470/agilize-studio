// GERADO AUTOMATICAMENTE a partir de marcas/ficticia-teste/identidade/marca.json — NÃO EDITE ESTE ARQUIVO.
// Para mudar: edite marca.json e rode  py sistema\identidade\gerar.py marcas\ficticia-teste
// fonte sha256=d4f992aaca112d3e43935defc4f4c0739de58b78ed4f1845fc2504584dc11d3f · gerador 1.1.0 · esquema agilize-studio/marca@1
// MARCA_ESTUDIO = identidade completa; TOKENS = valores planos; MARCA = formato esperado pela skill carrossel-photoshop.
var MARCA_ESTUDIO = {
 "esquema": "agilize-studio/marca@1",
 "_sobre": "MARCA FICT\u00cdCIA, EXCLUSIVA PARA TESTES (P1.3.2a). N\u00e3o \u00e9 cliente, n\u00e3o \u00e9 a AGILIZE e n\u00e3o deve ser usada em produ\u00e7\u00e3o. Paleta, fontes, formatos e regras s\u00e3o propositalmente diferentes dos da AGILIZE para provar que o gerador e o n\u00facleo n\u00e3o dependem de nomes ou valores de uma marca.",
 "marca": {
  "id": "ficticia-teste",
  "nome": "Marca Fict\u00edcia de Teste",
  "tipo": "cliente",
  "handle": "@ficticia_teste",
  "cta_padrao": "Chamada fict\u00edcia",
  "idioma": "pt-BR"
 },
 "oficial": {
  "_status": "FICT\u00cdCIO \u2014 dados sint\u00e9ticos de teste.",
  "cores": {
   "carvao": {
    "hex": "#1B1F24",
    "uso": "fundo escuro",
    "origem": "sint\u00e9tico (teste)"
   },
   "menta": {
    "hex": "#2FBF9F",
    "uso": "destaque",
    "origem": "sint\u00e9tico (teste)"
   },
   "menta_escura": {
    "hex": "#1E8C74",
    "uso": "segunda cor do gradiente",
    "origem": "sint\u00e9tico (teste)"
   },
   "osso": {
    "hex": "#F4F1EA",
    "uso": "texto sobre escuro",
    "origem": "sint\u00e9tico (teste)"
   }
  },
  "gradientes": {
   "menta": {
    "de": "menta",
    "para": "menta_escura",
    "angulo": 90,
    "origem": "sint\u00e9tico (teste)"
   }
  },
  "tipografia": {
   "titulo": {
    "familia": "Georgia",
    "pesos": [
     700
    ],
    "postscript": {
     "700": "Georgia-Bold"
    },
    "origem": "fonte do sistema (teste)"
   },
   "texto": {
    "familia": "Verdana",
    "pesos": [
     400
    ],
    "postscript": {
     "400": "Verdana"
    },
    "origem": "fonte do sistema (teste)"
   }
  },
  "logotipo": {
   "descricao": "nenhum (marca fict\u00edcia)",
   "arquivos": {
    "vetor": null,
    "png_alta": null
   },
   "status": "inexistente",
   "regra": "n\u00e3o criar logotipo para marca de teste"
  }
 },
 "padroes": {
  "_status": "FICT\u00cdCIO \u2014 regras sint\u00e9ticas, diferentes das da AGILIZE de prop\u00f3sito.",
  "formatos": {
   "quadrado": {
    "largura": 1200,
    "altura": 1200,
    "proporcao": "1:1",
    "status": "principal"
   },
   "paisagem": {
    "largura": 1600,
    "altura": 900,
    "proporcao": "16:9",
    "status": "previsto"
   }
  },
  "margens": {
   "segura_px": 64
  },
  "tipografia_minimos_px": {
   "manchete": {
    "min": 72,
    "max": 150
   },
   "apoio": {
    "min": 28,
    "ideal_max": 36,
    "max_linhas": 3
   },
   "rotulo": {
    "min": 16,
    "ideal": 20
   },
   "assinatura": {
    "min": 32
   }
  },
  "presenca_marca": {
   "todos_os_slides": false,
   "min_slides_destaque_medio_alto_pct": 40,
   "limiares_px": {
    "selo": 40,
    "medio": 50,
    "alto": 90
   }
  },
  "legibilidade": {
   "verificacao_celular_px": 360
  },
  "contraste": {
   "_status": "PROPOSTO (teste)",
   "texto_apoio_min": 4.5,
   "manchete_min": 3.0
  },
  "elementos_graficos": {
   "proibido_embutido": [
    "sombra"
   ],
   "ampliacao_max_pct": 120
  },
  "iluminacao": {
   "regra": "sint\u00e9tica",
   "luz_padrao_se_nao_definida": "alto-direita"
  },
  "composicao": {
   "estilo": "teste"
  }
 },
 "campanhas": {
  "_status": "Campanhas FICT\u00cdCIAS com nomes parecidos de prop\u00f3sito (e uma com o mesmo id de uma campanha da AGILIZE).",
  "v3-campanha-cobre": {
   "status": "fict\u00edcia \u2014 mesmo id de uma campanha de outra marca, valores pr\u00f3prios",
   "uso_futuro": "opcional",
   "cores": {
    "base": {
     "hex": "#0F2A3A",
     "uso": "fundo",
     "origem": "sint\u00e9tico (teste)"
    },
    "luz": {
     "hex": "#3A6F8F",
     "uso": "luz",
     "origem": "sint\u00e9tico (teste)"
    }
   },
   "contraste_pares": [
    {
     "texto": "osso",
     "fundo": "base",
     "papel": "apoio"
    }
   ]
  },
  "lancamento": {
   "status": "fict\u00edcia",
   "uso_futuro": "opcional",
   "cores": {
    "fundo": {
     "hex": "#102030",
     "uso": "fundo",
     "origem": "sint\u00e9tico (teste)"
    }
   },
   "tipografia": {
    "display": {
     "familia": "Trebuchet MS",
     "pesos": [
      700
     ],
     "postscript": {
      "700": "TrebuchetMS-Bold"
     },
     "nota": "teste"
    }
   }
  },
  "relancamento": {
   "status": "fict\u00edcia",
   "uso_futuro": "opcional",
   "cores": {
    "fundo": {
     "hex": "#203040",
     "uso": "fundo",
     "origem": "sint\u00e9tico (teste)"
    }
   }
  },
  "lancamento2": {
   "status": "fict\u00edcia (sem h\u00edfen: n\u00e3o \u00e9 prefixo amb\u00edguo de 'lancamento')",
   "uso_futuro": "opcional",
   "cores": {
    "fundo": {
     "hex": "#304050",
     "uso": "fundo",
     "origem": "sint\u00e9tico (teste)"
    }
   }
  }
 },
 "provisorio": {
  "_status": "FICT\u00cdCIO.",
  "neutros": {
   "cinza": {
    "hex": "#8A8F96",
    "uso": "texto apagado",
    "origem": "sint\u00e9tico (teste)"
   }
  },
  "compat_carrossel_photoshop": {
   "chrome": "nenhum"
  }
 },
 "pendente_aprovacao": [
  {
   "id": "PA-01",
   "tema": "Nenhum \u2014 marca fict\u00edcia de testes",
   "status": "aguardando dono"
  }
 ]
};
var TOKENS = {
 "cor-carvao": "#1B1F24",
 "cor-menta": "#2FBF9F",
 "cor-menta-escura": "#1E8C74",
 "cor-osso": "#F4F1EA",
 "gradiente-menta": "linear-gradient(90deg, #2FBF9F, #1E8C74)",
 "fonte-titulo": "Georgia",
 "fonte-titulo-ps-700": "Georgia-Bold",
 "fonte-texto": "Verdana",
 "fonte-texto-ps-400": "Verdana",
 "margem-segura": 64,
 "tipo-manchete-min": 72,
 "tipo-manchete-max": 150,
 "tipo-apoio-min": 28,
 "tipo-apoio-ideal-max": 36,
 "tipo-apoio-max-linhas": 3,
 "tipo-rotulo-min": 16,
 "tipo-rotulo-ideal": 20,
 "tipo-assinatura-min": 32,
 "marca-limiar-selo": 40,
 "marca-limiar-medio": 50,
 "marca-limiar-alto": 90,
 "marca-min-slides-destaque-pct": 40,
 "celular-verificacao": 360,
 "contraste-apoio-min": 4.5,
 "contraste-manchete-min": 3.0,
 "ampliacao-max-pct": 120,
 "formato-quadrado-largura": 1200,
 "formato-quadrado-altura": 1200,
 "formato-paisagem-largura": 1600,
 "formato-paisagem-altura": 900,
 "camp-v3-campanha-cobre-cor-base": "#0F2A3A",
 "camp-v3-campanha-cobre-cor-luz": "#3A6F8F",
 "camp-lancamento-cor-fundo": "#102030",
 "camp-lancamento-fonte-display": "Trebuchet MS",
 "camp-lancamento-fonte-display-ps-700": "TrebuchetMS-Bold",
 "camp-relancamento-cor-fundo": "#203040",
 "camp-lancamento2-cor-fundo": "#304050",
 "prov-cor-cinza": "#8A8F96"
};
var MARCA = {
 "tipo": "cliente",
 "nome": "Marca Fict\u00edcia de Teste",
 "handle": "@ficticia_teste",
 "cta": "Chamada fict\u00edcia",
 "chrome": "nenhum",
 "destaque": "#2FBF9F",
 "textoNoDestaque": "#1B1F24",
 "brilho": [
  "#2FBF9F",
  "#1E8C74"
 ],
 "anotacao": "#1E8C74",
 "simbolo": "",
 "logo": "",
 "fonteRegular": [
  "Verdana",
  "Verdana",
  "ArialMT"
 ],
 "fonteMedia": [
  "Georgia-Bold",
  "Georgia-Bold",
  "Arial-BoldMT"
 ],
 "papel": "#FFFFFF",
 "papelQuente": "#FFFFFF",
 "preto": "#1B1F24",
 "grafite": "#1B1F24",
 "tinta": "#1B1F24",
 "tinta2": "#555555",
 "muted": "#999999"
};
