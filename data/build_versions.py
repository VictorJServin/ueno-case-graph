#!/usr/bin/env python3
"""Writes site/data/versions.json: the curated content of the "Rey's version", "Gustale's version" and "Comparison" views.

Two charged former officers of Ueno Bank gave statements to prosecutors in Case 89/2026: Julio Rey (record of 4 Nov 2026,
his statement on pp. 19-24; rows rec:* with asserted_by "rey") and Juan Manuel Gustale (record of 1 Dec 2026, his statement
on pp. 15-44; rows gus:*). Each point below paraphrases rows that are already in data/raw (refs) and the script fails if a
ref does not exist, or if a quote is not the prov.quote of one of its refs, so nothing on these views lacks provenance.

Editorial rules: every sentence says who is speaking; both men get the same tone and level of detail; "contradict" only
for incompatible claims about the same thing; the note states the difference without saying who is right.
"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
rows = {}
for f in glob.glob(os.path.join(HERE, "raw", "*.jsonl")):
    for l in open(f, encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            rows.setdefault(r.get("id"), r)

def T(en, es): return {"en": en, "es": es}

def P(en, es, page, refs, quote=False):
    """One point. quote=True takes the prov.quote of the first ref (copied from the record by the row's author)."""
    q = ""
    if quote:
        q = ((rows.get(refs[0]) or {}).get("prov") or {}).get("quote") or ""
        if not q:
            sys.exit("versions.json: %s has no quote to show" % refs[0])
    return {"en": en, "es": es, "page": page, "quote": q, "refs": refs}

def side(*pts): return {"points": list(pts)}

def topic(n, ten, tes, rel, nen, nes, rey, gus):
    return {"id": "t%02d" % n, "title_en": ten, "title_es": tes, "relation": rel, "note_en": nen, "note_es": nes,
            "rey": side(*rey) if rey else None, "gustale": side(*gus) if gus else None}

g = "gus:event:%04d"
TOPICS = [
 topic(1, "Who conceived and ran the scheme", "Quién ideó y manejó el esquema", "contradict",
  "Rey describes Vázquez as the top decision-maker and traces the questioned 'facilities' to a BCP-approved plan prepared under Diego Duarte. Gustale says Rey and Torres designed and ran the scheme under pressure from Vázquez, that Rey admitted this to him, and that Duarte did not know of it.",
  "Rey describe a Vázquez como el máximo decisor y remonta las 'facilidades' cuestionadas a un plan aprobado por el BCP y preparado bajo Diego Duarte. Gustale dice que Rey y Torres idearon y manejaron el esquema bajo presión de Vázquez, que Rey se lo admitió y que Duarte no lo conocía.",
  [P("Rey says Miguel Vázquez was the main head and top decision-maker of the bank's board and of the group.",
     "Rey dice que Miguel Vázquez era la cabeza principal y el máximo decisor del directorio del banco y del grupo.", "p. 21", ["rec:role:0027"], quote=True),
   P("Rey says the 20-year feasibility plan approved by the BCP in mid-2024, prepared under Diego Duarte, already contained the 'facilities' now questioned, including constant transactions among related companies.",
     "Rey dice que el plan de factibilidad a 20 años aprobado por el BCP a mediados de 2024, preparado bajo Diego Duarte, ya contenía las 'facilidades' hoy cuestionadas, incluidas transacciones constantes entre vinculadas.", "p. 20", ["rec:event:0044", "rec:role:0020"], quote=True)],
  [P("Gustale says Rey, Torres and their team planned and ran the scheme with the pressure and consent of Vázquez, using companies with nominee owners.",
     "Gustale dice que Rey, Torres y su equipo planificaron y ejecutaron el esquema con la presión y anuencia de Vázquez, usando sociedades con dueños de fachada.", "p. 30", [g % 25], quote=True),
   P("Gustale says Rey visited him at home, admitted the scheme, apologised, and said it was devised at Vázquez's request; he says Rey called himself its ideologue and executor.",
     "Gustale dice que Rey lo visitó en su casa, admitió el esquema, le pidió disculpas y le dijo que se ideó por pedido de Vázquez; afirma que Rey se reconoció ideólogo y ejecutor.", "pp. 18, 22", [g % 5, g % 12]),
   P("Gustale says he, Duarte and Gómez Abente did not know the nature or scope of the loans until June 2026.",
     "Gustale dice que él, Duarte y Gómez Abente no conocían la naturaleza ni el alcance de los préstamos hasta junio de 2026.", "p. 15", [g % 2])]),

 topic(2, "What the board knew and approved", "Qué sabía y aprobó el directorio", "only_gustale",
  "Gustale's defence rests on the difference between the initial approvals he signed and the later overdrafts and transfers. The statement rows from Rey's record do not address what the other directors knew or signed.",
  "La defensa de Gustale se apoya en la diferencia entre las aprobaciones iniciales que firmó y los sobregiros y transferencias posteriores. Las filas de la declaración de Rey no abordan qué sabían o firmaron los demás directores.",
  None,
  [P("Gustale says he approved loans on 'decision sheets' carrying favourable recommendations from the commercial and risk areas, and that amounts later grew through overdrafts and extra disbursements the board did not approve.",
     "Gustale dice que aprobaba créditos sobre 'hojas de decisión' con recomendaciones favorables de las áreas comercial y de riesgos, y que los montos crecieron luego con sobregiros y desembolsos que el directorio no aprobó.", "pp. 23-24", [g % 14], quote=True),
   P("Gustale says he recalls signing initial credit lines for several of the borrowers but denies that his signature extends to later amounts or destinations.",
     "Gustale dice recordar haber firmado líneas iniciales para varias prestatarias, pero niega que su firma se extienda a montos o destinos posteriores.", "pp. 25-26", [g % 18], quote=True),
   P("Gustale says that as president he had a governance role only, with no access to the bank's system or accounts and no power to authorise payments.",
     "Gustale dice que como presidente tenía solo un rol de gobierno corporativo, sin acceso al sistema ni a las cuentas y sin poder autorizar pagos.", "p. 21", [g % 10], quote=True)]),

 topic(3, "Rey's own role", "El rol del propio Rey", "contradict",
  "Rey describes himself as the group's operations director and not the bank's. Gustale describes Rey as the group's CEO who controlled the bank's finance, operations, accounting and risk areas.",
  "Rey se describe como director de operaciones del grupo y no del banco. Gustale describe a Rey como CEO del grupo que controlaba las áreas de finanzas, operaciones, contabilidad y riesgos del banco.",
  [P("Rey says he was Operations Director of Grupo Vázquez, covering about 33 business units, and was not the bank's operations director.",
     "Rey dice que era Director Operativo del Grupo Vázquez, con unas 33 unidades de negocio, y que no era director de operaciones del banco.", "p. 21", ["rec:role:0025"]),
   P("Rey says he sat on the boards of Financiera Ueno, Visión Banco and Ueno Bank between 2021 and July 2026.",
     "Rey dice que integró los directorios de Financiera Ueno, Visión Banco y Ueno Bank entre 2021 y julio de 2026.", "pp. 20, 23", ["rec:role:0026"])],
  [P("Gustale says Rey was the CEO and Torres the CFO of Grupo Vázquez, with transversal control over all its companies, according to what director Carlos Impagliatelli also told him.",
     "Gustale dice que Rey era el CEO y Torres la CFO del Grupo Vázquez, con control transversal sobre todas sus empresas, según también le dijo el director Carlos Impagliatelli.", "p. 20", [g % 9], quote=True),
   P("Gustale says Rey led the bank's finance, operations, accounting, risk and administration with great secrecy, and with Torres and Vázquez ran each month-end close.",
     "Gustale dice que Rey lideraba finanzas, operaciones, contabilidad, riesgos y administración del banco con mucho hermetismo, y con Torres y Vázquez manejaba cada cierre mensual.", "pp. 21-22", [g % 11, g % 12])]),

 topic(4, "Role of Miguel Vázquez", "El rol de Miguel Vázquez", "partial",
  "Both put Vázquez at the top. Rey calls him the top decision-maker; Gustale says Vázquez delegated operations to Rey and Torres and pressed them for results, and that Vázquez himself denies knowing the details.",
  "Ambos ubican a Vázquez en la cima. Rey lo llama máximo decisor; Gustale dice que Vázquez delegaba la operativa en Rey y Torres y los presionaba por resultados, y que el propio Vázquez niega conocer los detalles.",
  [P("Rey says Vázquez was the main head and top decision-maker of the bank's board and the group.",
     "Rey dice que Vázquez era la cabeza principal y el máximo decisor del directorio del banco y del grupo.", "p. 21", ["rec:role:0027"]),
   P("Rey says that after the July 2026 separation Vázquez was the only person who remained a director of both the bank and the group.",
     "Rey dice que tras la separación de julio de 2026 Vázquez fue el único que siguió como director del banco y del grupo.", "p. 23", ["rec:role:0028"])],
  [P("Gustale says Vázquez told him he had delegated all operations to Rey and Torres, first defended Rey, and later blamed Torres.",
     "Gustale dice que Vázquez le dijo que delegaba toda la operativa en Rey y Torres, primero defendió a Rey y luego culpó a Torres.", "pp. 18-19", [g % 7]),
   P("Gustale says Vázquez always maintained he knew nothing, but admitted pushing staff to do 'whatever is necessary' to meet targets.",
     "Gustale dice que Vázquez siempre sostuvo que no sabía nada, pero admitió instar a hacer 'lo que sea necesario' para cumplir metas.", "p. 33", [g % 29], quote=True)]),

 topic(5, "Role of Mariana Torres", "El rol de Mariana Torres", "partial",
  "Both describe Torres as the group's finance chief. Gustale adds that she co-ran the scheme with Rey and took decisions without the board; the statement rows from Rey's record describe her title, her departure from the board and her receipt of the 'Delirio colectivo' email.",
  "Ambos describen a Torres como responsable financiera del grupo. Gustale agrega que manejó el esquema junto a Rey y tomó decisiones sin el directorio; las filas de la declaración de Rey describen su cargo, su salida del directorio y la recepción del correo 'Delirio colectivo'.",
  [P("Rey says Torres was Finance Director of the whole group and left the bank's board in the July 2026 separation of posts.",
     "Rey dice que Torres era Directora de Finanzas de todo el grupo y que dejó el directorio del banco en la separación de cargos de julio de 2026.", "pp. 21, 23", ["rec:role:0023", "rec:event:0066"]),
   P("Rey says the October 2025 'Delirio colectivo' email on the bank's real liquidity was addressed to Torres and to him.",
     "Rey dice que el correo 'Delirio colectivo' de octubre de 2025 sobre la liquidez real del banco iba dirigido a Torres y a él.", "p. 21", ["rec:event:0056"])],
  [P("Gustale says Torres, as group CFO, brought the list of about ten borrowers to the board in June 2026 and later argued they were no longer related parties.",
     "Gustale dice que Torres, como CFO del grupo, llevó al directorio en junio de 2026 la lista de unas diez prestatarias y luego sostuvo que ya no eran vinculadas.", "pp. 17, 30-31", [g % 3, g % 26]),
   P("Gustale says Torres, with Rey, moved more than USD 100 million into Wepa and Upay and raised a credit-card fee without board approval.",
     "Gustale dice que Torres, con Rey, destinó más de USD 100 millones a Wepa y Upay y subió una comisión de tarjetas sin aprobación del directorio.", "pp. 28-29", [g % 22, g % 24])]),

 topic(6, "The 'delinked' companies and who controlled them", "Las empresas 'desvinculadas' y quién las controlaba", "only_gustale",
  "Gustale describes who decided to treat the borrowers as unrelated and who ran them. The statement rows from Rey's record do not address the delinking.",
  "Gustale describe quién decidió tratar a las prestatarias como no vinculadas y quién las manejaba. Las filas de la declaración de Rey no abordan la desvinculación.",
  None,
  [P("Gustale says Rey and Torres decided on their own, in 2026, to treat Mowi, Hendy, Office Design, Aimé and Tuiu as unrelated because they had been 'sold', and he calls that view untenable under the banking law.",
     "Gustale dice que Rey y Torres decidieron por su cuenta, en 2026, tratar a Mowi, Hendy, Office Design, Aimé y Tuiu como no vinculadas porque habían sido 'vendidas', y califica esa postura de insostenible según la ley de bancos.", "pp. 30-31", [g % 26], quote=True),
   P("Gustale says the companies had nominee shareholders and directors and were in practice instruments of Rey and Torres.",
     "Gustale dice que las empresas tenían accionistas y directores de fachada y eran en la práctica instrumentos de Rey y Torres.", "p. 30", [g % 25])]),

 topic(7, "Where the money went", "Adónde fue el dinero", "agree",
  "Both say the loan money was used to cover the bank's own running costs, largely through ITTI (customer cashback, technology, staff). Gustale presents this as what Rey and Torres told him. The figures differ in kind: Rey gives about USD 900 million of loans used to defer expenses; Gustale says the board was first told of about USD 300 million of questionable loans.",
  "Ambos dicen que el dinero de los créditos se usó para cubrir costos propios del banco, en buena parte a través de ITTI (reintegros, tecnología, personal). Gustale lo presenta como lo que Rey y Torres le dijeron. Las cifras son de distinto tipo: Rey habla de unos USD 900 millones en créditos para diferir gastos; Gustale dice que al directorio se le habló primero de unos USD 300 millones en créditos cuestionables.",
  [P("Rey says about USD 900 million of related and unrelated loans were used to defer expenses, about USD 300 million of them for customer cashback and about USD 300 million for technology and other costs.",
     "Rey dice que unos USD 900 millones en créditos a vinculadas y no vinculadas se usaron para diferir gastos, unos USD 300 millones en reintegros y unos USD 300 millones en tecnología y otros.", "p. 22", ["rec:flow:0075"], quote=True),
   P("Rey says the bank's staff and technology costs at ITTI were funded by related companies selling property and software to the bank.",
     "Rey dice que los gastos de personal y tecnología del banco en ITTI se financiaban con ventas de inmuebles y software de las vinculadas al banco.", "p. 22", ["rec:flow:0074"])],
  [P("Gustale says Rey and Torres told the directors the money paid services, staff, licences, cashback and bank costs, and bought Visión Banco's legacy portfolio.",
     "Gustale dice que Rey y Torres explicaron a los directores que el dinero pagó servicios, personal, licencias, reintegros y costos del banco, y compró la cartera heredada de Visión Banco.", "p. 17", [g % 4], quote=True),
   P("Gustale says ITTI acted as a cost centre that paid salaries, licences, sponsorships and cashback for the bank and loss-making group units.",
     "Gustale dice que ITTI funcionaba como centro de costos que pagaba salarios, licencias, auspicios y reintegros del banco y de unidades deficitarias del grupo.", "pp. 31-33", [g % 27]),
   P("Gustale says Rey told him nobody kept the money: it paid sponsorships, about USD 10 million a month of cashback and USD 15 to 20 million a month of group salaries.",
     "Gustale dice que Rey le contó que nadie se quedó con el dinero: pagó auspicios, unos USD 10 millones mensuales en reintegros y entre USD 15 y 20 millones mensuales en salarios del grupo.", "p. 34", [g % 30], quote=True)]),

 topic(8, "Vinanzas and the Visión Banco legacy portfolio", "Vinanzas y la cartera heredada de Visión Banco", "partial",
  "Both refer to the 20-year plan the BCP approved in 2024. Rey says the plan itself contained the questioned facilities; Gustale says Vinanzas used money raised from the borrowers to buy the deferred Visión portfolio early, without the other directors' knowledge.",
  "Ambos mencionan el plan a 20 años aprobado por el BCP en 2024. Rey dice que el propio plan contenía las facilidades cuestionadas; Gustale dice que Vinanzas usó dinero obtenido de las prestatarias para comprar anticipadamente la cartera diferida de Visión, sin conocimiento de los demás directores.",
  [P("Rey says the 20-year feasibility plan approved by the BCP contained the facilities now questioned, including constant transactions among related companies.",
     "Rey dice que el plan de factibilidad a 20 años aprobado por el BCP contenía las facilidades hoy cuestionadas, incluidas transacciones constantes entre vinculadas.", "p. 20", ["rec:event:0044"]),
   P("Rey says Visión Banco was bought around January 2024 and absorbed by July 2024.",
     "Rey dice que Visión Banco se compró hacia enero de 2024 y se absorbió en julio de 2024.", "p. 20", ["rec:event:0043", "rec:event:0045"])],
  [P("Gustale says Vinanzas issued fixed-income instruments to the borrowers and used the cash to buy Visión Banco's legacy loans, deferred over 20 years under the 2024 plan.",
     "Gustale dice que Vinanzas emitía instrumentos de renta fija a las prestatarias y con esa caja compraba la cartera heredada de Visión Banco, diferida a 20 años por el plan de 2024.", "p. 33", [g % 28], quote=True),
   P("Gustale says part of the Nuevo Mundo, GSR and Grupo Berilo loans ended up in Vinanzas for that purpose.",
     "Gustale dice que parte de los créditos de Nuevo Mundo, GSR y Grupo Berilo terminó en Vinanzas con ese fin.", "pp. 27-28", [g % 20])]),

 topic(9, "The June 2026 sale of three loans to Vinanzas", "La venta de tres créditos a Vinanzas en junio de 2026", "only_gustale",
  "Gustale defends the sale of the Mowi, Grupo M and Hendy loans to Vinanzas, which the prosecution calls a prohibited operation. The statement rows from Rey's record do not address it.",
  "Gustale defiende la venta de los créditos de Mowi, Grupo M y Hendy a Vinanzas, que la Fiscalía califica de operación prohibida. Las filas de la declaración de Rey no la abordan.",
  None,
  [P("Gustale says the Superintendent of Banks demanded that the three loans leave the bank within days 'however possible' and did not object to a sale to Vinanzas.",
     "Gustale dice que el Superintendente de Bancos exigió que los tres créditos salieran del banco en pocos días 'como sea' y no objetó la venta a Vinanzas.", "p. 38", [g % 34], quote=True),
   P("Gustale says Vinanzas raised the cash by selling other genuine loans to Satec, HD Invest, Factopar and Sagaz, and denies any indirect financing by the bank.",
     "Gustale dice que Vinanzas obtuvo la caja vendiendo otra cartera real a Satec, HD Invest, Factopar y Sagaz, y niega toda financiación indirecta del banco.", "pp. 38-39", [g % 34])]),

 topic(10, "What the central bank knew", "Qué sabía el Banco Central", "agree",
  "Both say the central bank had supervisors permanently inside Ueno. Rey's point reaches this site through La Nación's report of his statement, not from the record pages. Gustale adds that the BCP's top officials knew of the operations from June 2026 and directed the response.",
  "Ambos dicen que el Banco Central tenía supervisores permanentes dentro de Ueno. El punto de Rey llega a este sitio por la nota de La Nación sobre su declaración, no por las páginas del acta. Gustale agrega que las autoridades del BCP conocieron las operaciones desde junio de 2026 y dirigieron la respuesta.",
  [P("Rey says, as reported by La Nación, that resident BCP supervisors had free, direct and permanent access to all movements, yet the first formal observation came only on 5 June 2026.",
     "Rey dice, según La Nación, que los supervisores residentes del BCP tenían acceso libre, directo y permanente a todos los movimientos, y aun así la primera observación formal llegó recién el 5 de junio de 2026.", "La Nación, 22 Nov 2026", ["dos5:event:0018"])],
  [P("Gustale says the BCP kept between 8 and 20 supervisors permanently inside the bank.",
     "Gustale dice que el BCP tenía entre 8 y 20 supervisores permanentes dentro del banco.", "p. 44", [g % 39], quote=True),
   P("Gustale says he learned of the loans from BCP notes in June 2026, and that the BCP's top officials knew of the operations from then on and directed the corrective measures.",
     "Gustale dice que conoció los créditos por notas del BCP en junio de 2026 y que desde entonces las autoridades del BCP conocían las operaciones y dirigieron las medidas correctivas.", "pp. 15, 36", [g % 2, g % 32])]),

 topic(11, "How Rey and Torres left the board", "Cómo salieron Rey y Torres del directorio", "contradict",
  "Rey attributes his departure in July 2026 to a shareholder requirement to separate group and bank posts. Gustale says Rey and Torres did not leave voluntarily but were removed at the demand of three directors and the Superintendent of Banks.",
  "Rey atribuye su salida en julio de 2026 a una exigencia del accionista de separar cargos del grupo y del banco. Gustale dice que Rey y Torres no salieron por voluntad propia, sino que fueron removidos a pedido de tres directores y del Superintendente de Bancos.",
  [P("Rey says he left the board in July 2026 by an extraordinary shareholders' meeting, which he attributes to OTP requiring separate directorships for the group and the financial companies; Torres left the bank's board in the same change.",
     "Rey dice que salió del directorio en julio de 2026 por asamblea extraordinaria, lo que atribuye a que OTP exigía separar las direcciones del grupo y de las empresas financieras; Torres dejó el directorio del banco en el mismo cambio.", "p. 23", ["rec:event:0066", "rec:role:0029"])],
  [P("Gustale says Rey and Torres did not leave of their own accord: he, Duarte and Gómez Abente demanded their removal from Vázquez, and the Superintendent and supervision managers demanded it too.",
     "Gustale dice que Rey y Torres no salieron por voluntad propia: él, Duarte y Gómez Abente exigieron a Vázquez su remoción, y también la exigieron el Superintendente y los gerentes de supervisión.", "pp. 18, 35", [g % 6, g % 31], quote=True)]),

 topic(12, "The 'Delirio colectivo' report", "El informe 'Delirio colectivo'", "agree",
  "Both say the liquidity warning from staff member Lucca de Barba went to Rey and Torres. Rey adds that, per its author, it was discussed with Vázquez; Gustale uses it to argue that the other directors were kept uninformed.",
  "Ambos dicen que la alerta de liquidez del funcionario Lucca de Barba fue a Rey y Torres. Rey agrega que, según su autor, se conversó con Vázquez; Gustale la usa para sostener que a los demás directores no se les informaba.",
  [P("Rey says Lucca de Barba emailed Torres and him on 13 October 2025 with a 20-page attachment on the bank's real liquidity channels, saying it had been discussed with Vázquez.",
     "Rey dice que Lucca de Barba les envió a Torres y a él, el 13 de octubre de 2025, un correo con un adjunto de 20 páginas sobre los canales reales de liquidez, diciendo que se había conversado con Vázquez.", "p. 21", ["rec:event:0056"], quote=True)],
  [P("Gustale says the 'Delirio colectivo' report was sent by Lucca de Barba only to Rey and Torres.",
     "Gustale dice que el informe 'Delirio colectivo' fue remitido por Lucca de Barba solo a Rey y Torres.", "p. 25", [g % 17], quote=True)]),

 topic(13, "Nubicom, Nuevo Mundo, GSR, Grupo Berilo and Office Design", "Nubicom, Nuevo Mundo, GSR, Grupo Berilo y Office Design", "only_gustale",
  "Gustale describes how part of these loans was diverted. The statement rows from Rey's record list Office Design among the firms whose loans deferred expenses (see 'Where the money went') but do not address these cases one by one.",
  "Gustale describe cómo se desvió parte de estos créditos. Las filas de la declaración de Rey incluyen a Office Design entre las firmas cuyos créditos difirieron gastos (ver 'Adónde fue el dinero'), pero no abordan estos casos uno a uno.",
  None,
  [P("Gustale says a Nubicom loan of about USD 70 million was approved without three directors' knowledge and that only about USD 35 million reached Nubicom, the rest going to ITTI.",
     "Gustale dice que un crédito a Nubicom de unos USD 70 millones se aprobó sin conocimiento de tres directores y que solo unos USD 35 millones llegaron a Nubicom, y el resto fue a ITTI.", "pp. 26-27", [g % 19], quote=True),
   P("Gustale says that of about USD 35 million lent to Nuevo Mundo, only about USD 25 million reached its project and the rest went to Vinanzas, and that GSR and Grupo Berilo followed the same pattern.",
     "Gustale dice que de unos USD 35 millones prestados a Nuevo Mundo solo unos USD 25 millones llegaron al proyecto y el resto fue a Vinanzas, y que GSR y Grupo Berilo siguieron el mismo patrón.", "pp. 27-28", [g % 20]),
   P("Gustale says Office Design 'paid' about USD 40 million to ITTI for a supposed software supply.",
     "Gustale dice que Office Design 'pagó' unos USD 40 millones a ITTI por una supuesta provisión de software.", "p. 28", [g % 21])]),

 topic(14, "Investment in Wepa and Upay", "Inversión en Wepa y Upay", "only_gustale",
  "Gustale describes an investment by the bank in two group payment companies. The statement rows from Rey's record do not address it.",
  "Gustale describe una inversión del banco en dos empresas de pagos del grupo. Las filas de la declaración de Rey no la abordan.",
  None,
  [P("Gustale says Rey and Torres put more than USD 100 million of the bank's money into Redisa (Wepa) and Redipro (Upay) in a month-end close without board approval, and that he found out in February 2026.",
     "Gustale dice que Rey y Torres destinaron más de USD 100 millones del banco a Redisa (Wepa) y Redipro (Upay) en un cierre contable sin aprobación del directorio, y que él lo descubrió en febrero de 2026.", "pp. 28-29", [g % 22], quote=True),
   P("Gustale says payments to Wepa and Upay set off compliance alerts and that he ordered suspicious-transaction reports if the alerts could not be closed.",
     "Gustale dice que pagos a Wepa y Upay dispararon alertas de cumplimiento y que ordenó reportes de operaciones sospechosas si no se cerraban.", "p. 25", [g % 16])]),

 topic(15, "Regularisation plan, resolution and Gustale's resignation", "Plan de regularización, resolución y renuncia de Gustale", "only_gustale",
  "Gustale describes the months before the resolution and calls the BCP's final decision irregular. The statement rows from Rey's record end with his departure in July 2026.",
  "Gustale describe los meses previos a la resolución y califica de irregular la decisión final del BCP. Las filas de la declaración de Rey terminan con su salida en julio de 2026.",
  None,
  [P("Gustale says about USD 100 million of property was handed over to cancel the Tuiu, Franede and Aimé loans, and group assets were offered for sale from July to October 2026.",
     "Gustale dice que se entregaron inmuebles por unos USD 100 millones para cancelar los créditos de Tuiu, Franede y Aimé, y que de julio a octubre de 2026 se ofrecieron activos del grupo.", "p. 37", [g % 33], quote=True),
   P("Gustale says the BCP asked for a 90-day plan to restore legal reserves on 30 October, then ordered resolution on 2 November on the basis of an external auditors' review, which he considers irregular.",
     "Gustale dice que el BCP pidió el 30 de octubre un plan de 90 días para reponer encajes y el 2 de noviembre dispuso la resolución sobre una revisión de auditores externos, lo que considera irregular.", "pp. 40-41", [g % 37], quote=True),
   P("Gustale says the BCP president had asked him not to resign, and that on 30 October 2026 he announced he would resign on 2 November.",
     "Gustale dice que el presidente del BCP le había pedido no renunciar y que el 30 de octubre de 2026 anunció que renunciaría el 2 de noviembre.", "p. 40", [g % 36])]),

 topic(16, "What each says about the other", "Qué dice cada uno del otro", "partial",
  "The statement rows from Rey's record describe Gustale only by his posts. Gustale gives a detailed account of private conversations in which, he says, Rey admitted the scheme; Rey's record rows contain nothing on those conversations.",
  "Las filas de la declaración de Rey describen a Gustale solo por sus cargos. Gustale da un relato detallado de conversaciones privadas en las que, según él, Rey admitió el esquema; las filas del acta de Rey no contienen nada sobre esas conversaciones.",
  [P("Rey says Gustale was the group's Legal Director and, in the July 2026 separation of posts, left the group and stayed on as the bank's President.",
     "Rey dice que Gustale era Director Jurídico del grupo y que, en la separación de cargos de julio de 2026, dejó el grupo y siguió como Presidente del banco.", "pp. 21, 23", ["rec:role:0021", "rec:role:0022"])],
  [P("Gustale says he fully trusted Rey for years, that Rey later admitted the scheme to him at his home and apologised, and that Rey apologised again on 3 November 2026.",
     "Gustale dice que confió plenamente en Rey durante años, que Rey luego le admitió el esquema en su casa y le pidió disculpas, y que volvió a disculparse el 3 de noviembre de 2026.", "pp. 18, 22", [g % 5], quote=True)]),

 topic(17, "Cash deliveries and certificates of deposit", "Entregas de efectivo y certificados de depósito", "only_rey",
  "Rey describes cash and deposit operations to shore up the bank. Gustale does not address them.",
  "Rey describe operaciones con efectivo y depósitos para sostener al banco. Gustale no las aborda.",
  [P("Rey says that, according to what Lucca de Barba told him, about USD 17 million and PYG 17,000 million in cash arrived at the bank one night around May 2025 in Vázquez's vehicle and were booked as recoveries of unpaid loans.",
     "Rey dice que, según le contó Lucca de Barba, unos USD 17 millones y Gs. 17.000 millones en efectivo llegaron al banco una noche hacia mayo de 2025 en el vehículo de Vázquez y se registraron como cobro de créditos impagos.", "p. 22", ["rec:flow:0071", "rec:flow:0072", "rec:event:0047"], quote=True),
   P("Rey says Grupo Vázquez bought certificates of deposit justified with those receipts, several endorsed to Vázquez, intending in 2026 to capitalise the bank.",
     "Rey dice que el Grupo Vázquez compró certificados de depósito justificados con esos recibos, varios endosados a Vázquez, con la intención de capitalizar el banco en 2026.", "pp. 22-23", ["rec:flow:0073"])],
  None),

 topic(18, "Pear S.R.L. and the voting-machine contract", "Pear S.R.L. y el contrato de las máquinas de votación", "only_rey",
  "Rey raises a property sale linked to Francisco Peña Palacios and payments tied to the voting-machine contract. Gustale does not address either. Francisco Peña Palacios is presumed innocent.",
  "Rey menciona una venta de inmueble vinculada a Francisco Peña Palacios y pagos ligados al contrato de máquinas de votación. Gustale no aborda ninguno de los dos. Francisco Peña Palacios se presume inocente.",
  [P("Rey says a property was sold to Pear S.R.L., which he attributes to Francisco Peña Palacios, for USD 2.7 to 3 million, and that the instalments were in fact paid by Grupo Vázquez through a supposed fodder payment.",
     "Rey dice que un inmueble se vendió a Pear S.R.L., que atribuye a Francisco Peña Palacios, por USD 2,7 a 3 millones, y que las cuotas las pagó en realidad el Grupo Vázquez mediante un supuesto pago de forraje.", "p. 23", ["rec:flow:0077", "rec:flow:0076"], quote=True),
   P("Rey says Comitia made payments to ITTI in connection with the award of the voting machines.",
     "Rey dice que Comitia hacía pagos a ITTI en relación con la adjudicación de las máquinas de votación.", "p. 23", ["rec:flow:0078"])],
  None),

 topic(19, "Gustale's hand-drawn diagram", "El diagrama manuscrito de Gustale", "only_gustale",
  "Gustale's own sketch of the scheme, filed by his lawyer. It is his drawing, with his own question marks, not evidence.",
  "El propio croquis del esquema hecho por Gustale, presentado por su abogado. Es su dibujo, con sus propios signos de interrogación, no una prueba.",
  None,
  [P("Gustale's sketch places Vázquez at the top under 'Instigador ???', with Rey and Torres as the 'intellectual and material authors' of the scheme.",
     "Gustale, en su croquis, ubica a Vázquez arriba bajo 'Instigador ???', con Rey y Torres como 'autores intelectuales y materiales' del esquema.", "p. 45", [g % 41], quote=True),
   P("Gustale's sketch marks the initial credit lines as good-faith acts of the board, and the later overdrafts by Rey and Torres as 'irregular', annotated '¿Dolo?', before the money flows to ITTI and Vinanzas.",
     "Gustale, en su croquis, marca las líneas iniciales como actos de buena fe del directorio, y los sobregiros posteriores de Rey y Torres como 'irregulares', con la anotación '¿Dolo?', antes de que el dinero fluya a ITTI y Vinanzas.", "p. 45", [g % 41, g % 40])]),

 topic(20, "The directors' note of 19 June 2026", "La nota de los directores del 19 de junio de 2026", "only_gustale",
  "A note by three directors, annexed to Gustale's statement. The note is dated 19 June 2026; its digital-signature stamps are dated 22 and 23 June 2026.",
  "Una nota de tres directores, anexada a la declaración de Gustale. La nota está fechada el 19 de junio de 2026; sus sellos de firma digital tienen fecha 22 y 23 de junio de 2026.",
  None,
  [P("Gustale, Duarte and Gómez Abente state in the note that they had no full knowledge of the credit operations with eleven named companies, and ask that this be recorded to disclaim responsibility.",
     "Gustale, Duarte y Gómez Abente manifiestan en la nota que no tenían conocimiento acabado de las operaciones con once sociedades nombradas, y piden que conste para deslindar responsabilidades.", "pp. 47-48", [g % 42], quote=True),
   P("Gustale says that at the same time the three directors asked Vázquez for an indemnity letter, which he says Vázquez agreed to sign.",
     "Gustale dice que al mismo tiempo los tres directores pidieron a Vázquez una carta de indemnidad, que según él Vázquez aceptó firmar.", "p. 35", [g % 31], quote=True)]),
]

V = {
 "as_of": "2026-12-01",
 "records": {
  "rey": {"name": "Julio Rey",
          "role_en": "Former Ueno Bank director (board member until July 2026), reported as the bank's former vice-president; by his own account, Operations Director of Grupo Vázquez.",
          "role_es": "Exdirector de Ueno Bank (miembro del directorio hasta julio de 2026), señalado como exvicepresidente del banco; según su propia versión, Director Operativo del Grupo Vázquez.",
          "doc_en": "Acta de Declaración Indagatoria, Case 89/2026, dated 4 November 2026 (24 pages; his statement on pp. 19-24). The press dates the statement to 18 November 2026.",
          "doc_es": "Acta de Declaración Indagatoria, Causa 89/2026, fechada el 4 de noviembre de 2026 (24 páginas; su declaración en pp. 19-24). La prensa fecha la declaración el 18 de noviembre de 2026.",
          "status_en": "Charged in Case 89/2026; presumed innocent.",
          "status_es": "Imputado en la Causa 89/2026; rige la presunción de inocencia."},
  "gustale": {"name": "Juan Manuel Gustale",
              "role_en": "Former president of the board of Ueno Bank (board member 2025-2026 per the prosecution), until his announced resignation at the end of October 2026.",
              "role_es": "Expresidente del directorio de Ueno Bank (miembro del directorio en 2025-2026 según la Fiscalía), hasta su renuncia anunciada a fines de octubre de 2026.",
              "doc_en": "Acta de Declaración Indagatoria, Case 89/2026, dated 1 December 2026 (48 pages; his statement on pp. 15-44, his hand-drawn diagram on p. 45 and a directors' note of 19 June 2026 on pp. 47-48).",
              "doc_es": "Acta de Declaración Indagatoria, Causa 89/2026, fechada el 1 de diciembre de 2026 (48 páginas; su declaración en pp. 15-44, su diagrama manuscrito en p. 45 y una nota de directores del 19 de junio de 2026 en pp. 47-48).",
              "status_en": "Charged in Case 89/2026; presumed innocent.",
              "status_es": "Imputado en la Causa 89/2026; rige la presunción de inocencia."}
 },
 "topics": TOPICS,
}

# at most one quote per side per topic, so neither man's column is weighted by more quotations
for t in TOPICS:
    for who in ("rey", "gustale"):
        seen = False
        for p in (t[who] or {}).get("points", []):
            if p["quote"] and seen: p["quote"] = ""
            seen = seen or bool(p["quote"])

# ---------------- checks
def refs(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "refs": yield from v
            else: yield from refs(v)
    elif isinstance(o, list):
        for v in o: yield from refs(v)
missing = sorted({r for r in refs(V) if r not in rows})
if missing: sys.exit("versions.json: refs not found in data/raw: %s" % missing)
errs = []
for i, t in enumerate(TOPICS, 1):
    assert t["id"] == "t%02d" % i
    rel = t["relation"]
    if rel not in ("contradict", "partial", "agree", "only_rey", "only_gustale"): errs.append("%s bad relation" % t["id"])
    if (rel == "only_rey") != (t["gustale"] is None) or (rel == "only_gustale") != (t["rey"] is None): errs.append("%s relation vs sides" % t["id"])
    for who, lead_en, lead_es, voice in (("rey", "Rey ", "Rey ", "rey"), ("gustale", "Gustale", "Gustale", "defence")):
        for p in (t[who] or {}).get("points", []):
            if not p["refs"]: errs.append("%s point without refs" % t["id"])
            if not (p["en"].startswith(lead_en) and p["es"].startswith(lead_es)): errs.append("%s %s point not attributed: %s" % (t["id"], who, p["en"][:40]))
            for r in p["refs"]:
                by = rows[r]["prov"]["asserted_by"]
                if by != voice: errs.append("%s %s cites %s asserted by %s" % (t["id"], who, r, by))
            if p["quote"] and len(p["quote"].split()) > 12: errs.append("%s quote too long" % t["id"])
blob = json.dumps(V, ensure_ascii=False)
for bad in ("López Moreira", "Lopez Moreira", "lopez-moreira"):
    if bad in blob: errs.append("mentions %s" % bad)
if errs: sys.exit("versions.json:\n  " + "\n  ".join(errs))
out = os.path.join(os.path.dirname(HERE), "site", "data", "versions.json")
json.dump(V, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print("versions.json: %d topics %s, %d distinct rows cited, all present" % (len(TOPICS), dict(Counter(t["relation"] for t in TOPICS)), len(set(refs(V)))))
