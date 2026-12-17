const FICHA = {"formato":"cuento","semilla":5,"actores":{"ana":{"ropa":"vestido","color":"rojo","pelo":"trenzas"},"pedro":{"ropa":"camisa","color":"azul"}},"propios":["propio_toma_luna"],
"actos":[
 {"recurso":"toma","toma":"propio_toma_luna","hora":"noche","entra":"corte"},
 {"recurso":"grafico","hora":"dia","lugar":"estudio","entra":"circulo","grafico":{"tipo":"curva","datos":{"interes":{"capital":100,"tasa":10,"anios":30},"unidad":"soles"}}},
 {"recurso":"comparacion","hora":"dia","entra":"barrido","lados":[{"id":"lado1","nombre":"Perú","pais":"pe","lugar":"sierra","objetos":[{"id":"ll","tipo":"llama","x":50,"escala":0.8}],"elenco":[]},{"id":"lado2","nombre":"Chile","pais":"cl","lugar":"costa","objetos":[{"id":"bq","tipo":"velero","x":50,"escala":0.7,"pais":"cl"}],"elenco":[]}]},
 {"lugar":"bajo_agua","hora":"dia","entra":"subir","luz":"natural","frente":"particulas","objetos":[{"id":"cora","tipo":"emoji","texto":"❤️","x":30,"y":30}],"elenco":[{"id":"ana","x":70}]},
 {"lugar":"plaza","hora":"atardecer","entra":"acercar","luz":"foco","frente":"multitud","objetos":[{"id":"urna","tipo":"urna","x":60}],"elenco":[{"id":"pedro","x":35,"mira":"derecha"}]}
],
"escenas":[
 {"id":"E1","acto":0,"ini":0,"fin":4,"voz":"La Luna gira alrededor de la Tierra.","palabras":[[0,0.5,"La"],[0.5,1,"Luna"],[1,1.5,"gira"]],"camara":{"a":[50,55],"zoom":1.3,"mueve":"aleja"},"acciones":[{"quien":"toma","hace":"momento","t":1}]},
 {"id":"E2","acto":1,"ini":4,"fin":8,"voz":"El dinero crece.","palabras":[[4,4.5,"El"],[4.5,5,"dinero"]],"camara":{"a":"todo","mueve":"quieta"},"acciones":[{"quien":"grafico","hace":"avanza","hasta":1,"t":4.3}]},
 {"id":"E3","acto":2,"ini":8,"fin":12,"voz":"Perú y Chile.","palabras":[[8,8.5,"Perú"],[8.5,9,"Chile"]],"camara":{"a":"fija"},"acciones":[{"quien":"lado2","hace":"aparece","t":9}]},
 {"id":"E4","acto":3,"ini":12,"fin":16,"voz":"Ana nada hacia arriba.","palabras":[[12,12.5,"Ana"],[12.5,13,"nada"]],"camara":{"a":"ana","zoom":1.4,"mueve":"sube"},"acciones":[{"quien":"ana","hace":"vuela","a":40,"y":55,"t":12.5},{"quien":"cora","hace":"late","t":12.3}]},
 {"id":"E5","acto":4,"ini":16,"fin":20,"voz":"Pedro vota.","palabras":[[16,16.5,"Pedro"],[16.5,17,"vota"]],"camara":{"a":"pedro","zoom":2,"mueve":"acerca"},"acciones":[{"quien":"pedro","hace":"senala","t":16.6},{"quien":"urna","hace":"brilla","t":17}]}
]};
