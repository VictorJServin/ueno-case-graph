#!/usr/bin/env python3
"""Generates gus.sources.jsonl and gus.events.jsonl: the record of Juan Manuel Gustale's investigative statement
(Acta de Declaración Indagatoria, Case 89/2026, 1 December 2026, 48 pages). Run: python3 data/build_gus.py

Rules applied here, on top of SPEC.md and docs/BOT_HANDOFF.md:
- pp. 1-14 restate the prosecution's account already encoded from Rey's record (rec.*); only page 1 (date, prosecutor,
  offences listed for Gustale) is encoded, as one prosecution event;
- p. 15 opens with Gustale's personal details: none of it is recorded;
- everything Gustale says is asserted_by "defence" (a defendant's own account), titled "Gustale states: ..." and, where it
  concerns other people, marked as his unverified account with the presumption of innocence;
- people are named only if they already have an entity in the graph, are public officials, or hold a role stated by the
  prosecution; bank officers, company staff and witnesses he names are described by role only, also in quotes;
- no health details, family details, ID numbers or addresses (the record contains all of these);
- quotes (<= 12 words) were copied from the page images; confidence "high" only for pages read on the image.
"""
import json, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "raw")
TITLE = "Acta de Declaración Indagatoria de Juan Manuel Gustale, Causa 89/2026"
# pages opened as images and read directly (others rest on the OCR text only)
SEEN = {1, 15, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 33, 34, 35, 36, 37, 38, 39, 40, 41, 44, 45, 46, 47, 48}

G, REY, TOR, MV = "person:juan-manuel-gustale", "person:julio-rey", "person:mariana-torres", "person:miguel-vazquez"
DUA, GA, MON = "person:diego-duarte", "person:alejandro-gomez-abente", "person:diana-mongelos"
UB, GV, BCP, SIB = "org:ueno-bank", "org:grupo-vazquez", "auth:bcp", "auth:superintendencia-de-bancos"
ITTI, VIN, REDISA, REDIPRO = "org:itti", "org:vinanzas", "org:redisa", "org:redipro"
INSF, CARV, RIV, ALDO = "person:holger-insfran", "person:carlos-carvallo", "person:fernando-rivarola", "person:aldo-rodriguez"
LIANA, MAG, MORA, IMP = "person:liana-caballero", "person:marco-aurelio-gonzalez", "person:miguel-angel-mora", "person:carlos-impagliatelli"
THREE = [G, DUA, GA]

PI3_EN = "Rey, Torres and Vázquez are presumed innocent."
PI3_ES = "Rey, Torres y Vázquez se presumen inocentes."
PI2_EN = "Rey and Torres are presumed innocent."
PI2_ES = "Rey y Torres se presumen inocentes."
UNV_EN = "This is Gustale's unverified account."
UNV_ES = "Es la versión no verificada de Gustale."

events, used_pages = [], set()

def ev(date, ten, tes, den, des, parties, page, loc, quote="", by="defence", cat="statement", amount=None, cur=None, note="", conf=None):
    assert ten.startswith(("Gustale states", "Gustale's lawyer", "Record of")), ten
    assert len(quote.split()) <= 12, quote
    if quote:
        assert page in SEEN, (page, quote)
    if conf is None:
        conf = "high" if page in SEEN else "medium"
    if page in SEEN:
        note = ("Read on the page image. " + note).strip()
    else:
        note = ("Taken from the OCR text; page image not opened. " + note).strip()
    prec = {4: "year", 7: "month"}.get(len(date), "day")
    used_pages.add(page)
    events.append({"id": "gus:event:%04d" % (len(events) + 1), "date": date, "date_precision": prec, "category": cat,
                   "title_en": ten, "title_es": tes, "detail_en": den, "detail_es": des, "parties": parties,
                   "amount": amount, "currency": cur,
                   "prov": {"asserted_by": by, "source": "src:gustale-acta-p%02d" % page, "locator": loc, "quote": quote,
                            "confidence": conf, "note": note}})

# ---------------- page 1: the prosecution's frame (the recital on pp. 1-14 is already in rec.*)
ev("2026-12-01", "Record of Gustale's investigative statement before prosecutors",
   "Acta de la declaración indagatoria de Gustale ante la Fiscalía",
   "Dated Asunción, 1 Dec 2026, 08:00 (closed 11:30, p. 44), before prosecutor Francisco Cabrera Sanabria of anti-corruption unit 7, with defence lawyers José Miguel Fernández Zacur and Marcio Battilana. The record names him as alleged author of conduct in situations of crisis (art. 179), breach of trust (art. 192), attempted fraud (art. 187) and breach of the duty to keep commercial books (art. 181), in relation to art. 29(2), all of the Penal Code. Pages 1-14 restate the prosecution's account already recorded from Rey's record. Gustale is charged and presumed innocent.",
   "Fechada en Asunción el 01/12/2026, 08:00 (cierre 11:30, p. 44), ante el agente fiscal Francisco Cabrera Sanabria de la Unidad Anticorrupción N.º 7, con los abogados defensores José Miguel Fernández Zacur y Marcio Battilana. El acta le atribuye en carácter de autor conducta indebida en situaciones de crisis (art. 179), lesión de confianza (art. 192), tentativa de estafa (art. 187) y violación de llevar libros de comercio (art. 181), en concordancia con el art. 29 inc. 2, todos del Código Penal. Las páginas 1 a 14 repiten el relato fiscal ya registrado a partir del acta de Rey. Gustale está imputado y se presume inocente.",
   [G, "auth:ministerio-publico", "person:francisco-cabrera", "person:jose-miguel-fernandez-zacur", "person:marcio-battilana", UB],
   1, "p. 1, para. 1", quote="en carácter de autor en la comisión de los hechos punibles", by="prosecution", cat="criminal",
   note="Rey's record (4 Nov 2026) lists the same four articles.")

# ---------------- pp. 15-44: Gustale's statement
ev("2026-06", "Gustale states: he did not know the nature or scope of the loans until BCP notes in June 2026",
   "Gustale declara: no conocía la naturaleza ni el alcance de los préstamos hasta las notas del BCP de junio de 2026",
   "Gustale says he learned of the loans in June 2026 from notes the central bank sent to Ueno. After the first note, he, Alejandro Gómez Abente and Diego Duarte asked the rest of the board for explanations, and Julio Rey and Mariana Torres assured them that all was well and that the companies were not related parties. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que se enteró de los préstamos en junio de 2026 por notas del Banco Central a Ueno. Tras la primera nota, él, Alejandro Gómez Abente y Diego Duarte pidieron explicaciones al resto del directorio, y Julio Rey y Mariana Torres les aseguraron que todo estaba bien y que las empresas no eran vinculadas. " + UNV_ES + " " + PI2_ES,
   [G, GA, DUA, REY, TOR, BCP, UB], 15, "p. 15, para. 'DIJO', first point", quote="no conocía la naturaleza ni el alcance de los préstamos")

ev("2026-06", "Gustale states: after a second BCP note, Vázquez made Rey and Torres disclose the operations",
   "Gustale declara: tras una segunda nota del BCP, Vázquez hizo que Rey y Torres revelaran las operaciones",
   "Gustale says that after a second BCP note Duarte reviewed the bank's top 50 debtors and the risk manager told the directors those files were reserved and handled only by Rey and Torres with Vázquez. At a meeting in Gustale's office, he says, Vázquez told Rey and Torres to tell the board everything, and Torres brought a printed spreadsheet of about ten companies that had received large account credits (among them Mowi, Grupo M, Hendy, Tuiu, Franede, Aimé, Dataforge, Match, Model, Office Design and Henrici). He says Diana Mongelós later told them she had not known either. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que tras una segunda nota del BCP, Duarte revisó los 50 principales deudores y la gerente de riesgos les dijo que esas carpetas eran reservadas y que solo Rey y Torres las manejaban con Vázquez. En una reunión en la oficina de Gustale, afirma, Vázquez pidió a Rey y Torres que contaran todo al directorio, y Torres trajo una planilla impresa con unas diez sociedades que habían recibido acreditaciones importantes (entre ellas Mowi, Grupo M, Hendy, Tuiu, Franede, Aimé, Dataforge, Match, Model, Office Design y Henrici). Dice que Diana Mongelós le manifestó luego que tampoco lo sabía. " + UNV_ES + " " + PI3_ES,
   [G, DUA, GA, REY, TOR, MV, MON, "org:mowi", "org:grupo-m", "org:grupo-hendy", "org:tuiu", "org:franede", "org:aime", "org:dataforge", "org:match-sa", "org:model", "org:office-design", "org:henrici"],
   17, "p. 17, para. 1", quote="ábranle todo ya a todo el Directorio",
   note="The quoted words are Gustale's account of what Vázquez said.")

ev("2026-06", "Gustale states: Rey and Torres said the money paid the bank's costs and bought the Visión Banco legacy portfolio",
   "Gustale declara: Rey y Torres dijeron que el dinero pagó costos del banco y compró la cartera heredada de Visión Banco",
   "According to Gustale, Rey and Torres explained that the amounts went partly to pay services, staff, software licences, customer cashback, bank operating costs and contractual obligations, and partly to buy the portfolio inherited from Visión Banco so as to speed up repayment of the 'regulatory portfolio' that the BCP had allowed to be deferred over 20 years. He sums it up as triangulated funds used for the bank's benefit but disbursed by third parties so as not to burden the bank's balance sheet. " + UNV_EN + " " + PI2_EN,
   "Según Gustale, Rey y Torres explicaron que los montos se destinaron en parte a pagar servicios, personal, licencias de software, reintegros, costos operativos del banco y obligaciones contractuales, y en parte a comprar la cartera heredada de Visión Banco para acelerar el repago de la 'cartera regulatoria' que el BCP había diferido a 20 años. Lo resume como fondos triangulados aplicados en beneficio del banco pero desembolsados por terceros para no castigar el balance. " + UNV_ES + " " + PI2_ES,
   [REY, TOR, UB, "org:vision-banco", BCP], 17, "p. 17, para. 1 (middle)", quote="eran desembolsados por terceros para no castigar el balance")

ev("2026-06", "Gustale states: Rey came to his home, admitted the scheme and apologised",
   "Gustale declara: Rey fue a su casa, admitió el esquema y le pidió disculpas",
   "Gustale says that after the matter came to light Rey visited him at home, described how the operations had been carried out, apologised for hiding them and said he had kept him out of it to protect him. He says Rey told him the transactions were devised at Vázquez's request to speed up payments for bank services and the Visión portfolio purchase, that he felt pressured by Vázquez, and that nobody had 'taken' the money. He says Rey apologised again on 3 Nov 2026 at the police investigations directorate, after their detention. " + UNV_EN + " Rey and Vázquez are presumed innocent.",
   "Gustale dice que, descubierto el asunto, Rey lo visitó en su casa, le contó cómo se hicieron las operaciones, le pidió disculpas por ocultárselas y le dijo que no le había contado nada para protegerlo. Afirma que Rey le dijo que las transacciones se idearon por pedido de Vázquez para acelerar pagos de servicios del banco y la compra de la cartera de Visión, que se sentía presionado por Vázquez y que nadie se 'llevó' la plata. Dice que Rey volvió a disculparse el 3 de noviembre de 2026 en la Dirección de Investigación de Delitos, tras la detención de ambos. " + UNV_ES + " Rey y Vázquez se presumen inocentes.",
   [G, REY, MV], 18, "p. 18, para. 1; also p. 15", quote="no te conté nada para no comprometerte",
   note="Part of the passage concerns a third party's health; it is deliberately left out.")

ev("2026-07", "Gustale states: Rey and Torres did not leave the board voluntarily; three directors and the Superintendent demanded their removal",
   "Gustale declara: Rey y Torres no dejaron el directorio por voluntad propia; tres directores y el Superintendente exigieron su remoción",
   "Gustale denies that Rey and Torres left the board of their own accord. He says he, Duarte and Gómez Abente demanded their immediate removal from Vázquez once they learned what had happened, and that the Superintendent of Banks and the supervision managers also demanded it at a meeting. He says both were removed in early July 2026. " + UNV_EN + " " + PI2_EN,
   "Gustale niega que Rey y Torres salieran del directorio por voluntad propia. Dice que él, Duarte y Gómez Abente exigieron a Vázquez su salida inmediata al enterarse de lo ocurrido, y que el Superintendente de Bancos y los gerentes de supervisión también la exigieron en una reunión. Afirma que ambos fueron removidos a inicios de julio de 2026. " + UNV_ES + " " + PI2_ES,
   [REY, TOR, G, DUA, GA, MV, SIB, UB], 18, "p. 18, para. 1 (end); p. 35", quote="hayan salido del Directorio por voluntad propia")

ev("2026-06", "Gustale states: Vázquez first defended Rey, then blamed Torres",
   "Gustale declara: Vázquez primero defendió a Rey y luego culpó a Torres",
   "Gustale says Vázquez told him Rey and Torres 'did what they wanted' in finance, accounting, operations and payments and that he had delegated all operations to them. At first, he says, Vázquez defended Rey, said the companies should not be acknowledged as related and asked Gustale to validate that position before the BCP; Gustale says he refused, citing arts. 46 and 47 of the General Banking Law. Later, he says, Vázquez called the conduct irregular but said Torres, not Rey, had devised the scheme. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que Vázquez le manifestó que Rey y Torres 'hacían lo que querían' en lo financiero, contable, operativo y de pagos y que les delegaba toda la operativa. Al principio, afirma, Vázquez defendió a Rey, dijo que no debían reconocer a las empresas como vinculadas y le pidió validar esa postura ante el BCP; Gustale dice que se negó, citando los arts. 46 y 47 de la Ley General de Bancos. Más tarde, según él, Vázquez admitió que lo ocurrido era irregular pero atribuyó la idea a Torres y no a Rey. " + UNV_ES + " " + PI3_ES,
   [MV, REY, TOR, G, BCP], 19, "p. 18 last para. - p. 19 para. 1", quote="había que “defender a muerte” ante el BCP la labor",
   note="Quoted words are Gustale's account of what Vázquez said.")

ev("2026-06", "Gustale states: in June the Superintendency told the three directors the problem came from Rey, Torres and Vázquez",
   "Gustale declara: en junio la Superintendencia dijo a los tres directores que el problema venía de Rey, Torres y Vázquez",
   "Gustale says he, Duarte and Gómez Abente asked the BCP for an urgent meeting and were received by Superintendent of Banks Holger Insfrán, manager Fernando Rivarola and other officials. He says the officials told them the problem originated with Rey, Torres and Vázquez, cleared the three directors, asked them not to resign and asked that Vázquez stop attending BCP meetings and leave the board. He offers BCP officials, among them Rivarola and legal manager Aldo Rodríguez, as witnesses. This is Gustale's unverified account of what officials said; Insfrán and Rodríguez are charged in a related case. Insfrán, Rivarola, Rodríguez, Rey, Torres and Vázquez are presumed innocent.",
   "Gustale dice que él, Duarte y Gómez Abente pidieron con urgencia una reunión al BCP y fueron recibidos por el Superintendente de Bancos Holger Insfrán, el gerente Fernando Rivarola y otros funcionarios. Afirma que estos les dijeron que el problema se originó en Rey, Torres y Vázquez, deslindaron a los tres directores, les pidieron no renunciar y pidieron que Vázquez dejara de asistir a las reuniones y saliera del directorio. Ofrece como testigos a funcionarios del BCP, entre ellos Rivarola y el gerente jurídico Aldo Rodríguez. Es la versión no verificada de Gustale sobre lo que dijeron los funcionarios; Insfrán y Rodríguez están imputados en una causa conexa. Insfrán, Rivarola, Rodríguez, Rey, Torres y Vázquez se presumen inocentes.",
   [G, DUA, GA, INSF, RIV, ALDO, SIB, BCP, REY, TOR, MV], 19, "p. 19 last para. - p. 20 para. 1", quote="solamente dos personas habían conocido y ejecutado esto")

ev("2026-07", "Gustale states: director Carlos Impagliatelli said Rey and Torres had sweeping powers across the group and Vinanzas",
   "Gustale declara: el director Carlos Impagliatelli dijo que Rey y Torres tenían poderes amplios en el grupo y en Vinanzas",
   "Gustale says Carlos Impagliatelli, who joined the bank's board in July 2026, told the three directors he did not run Vinanzas's finances or operations and acted essentially as a debt collector, and later acknowledged that Rey and Torres had 'plenipotentiary' powers across Grupo Vázquez and did as they wished with Vinanzas. Gustale describes Rey as the CEO and Torres as the CFO of Grupo Vázquez, with transversal control over the whole group. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que Carlos Impagliatelli, que ingresó al directorio del banco en julio de 2026, explicó a los tres directores que no manejaba las finanzas ni la operativa de Vinanzas y que su función era básicamente de cobrador, y que luego reconoció que Rey y Torres tenían poderes 'plenipotenciarios' en todo el Grupo Vázquez y hacían lo que querían con Vinanzas. Gustale describe a Rey como CEO y a Torres como CFO del Grupo Vázquez, con control transversal sobre el conjunto. " + UNV_ES + " " + PI2_ES,
   [IMP, REY, TOR, VIN, GV, UB], 20, "p. 20, para. 1 (second half)", quote="Julio Rey, como CEO del Grupo Vázquez y Mariana Torres, como CFO")

ev("2026-12-01", "Gustale states: as director and president he had a governance role only and no access to the bank's systems",
   "Gustale declara: como director y presidente tenía solo un rol de gobierno corporativo y no accedía a los sistemas del banco",
   "Gustale says his role was corporate governance and representing the bank; executive and operational tasks belonged to the general manager and the area managers. He says he, Duarte and Gómez Abente had no operational access to the bank's 'Bankitti' system or its accounts, could not make disbursements or overdrafts, and that he signed no bank cheques and authorised no supplier payments. He asks prosecutors to check this against the bank's manuals, delegations, authorisation sheets and system logs.",
   "Gustale dice que su función era de gobierno corporativo y de representación del banco; las tareas ejecutivas y operativas correspondían a la Gerencia General y a las gerencias de área. Afirma que ni él, ni Duarte, ni Gómez Abente tenían acceso operativo al sistema 'Bankitti' ni a las cuentas, no podían hacer desembolsos ni sobregiros, y que él no firmaba cheques del banco ni autorizaba pagos a proveedores. Pide que se contraste con los manuales, delegaciones, hojas de autorización y registros del sistema.",
   [G, DUA, GA, UB], 21, "p. 21, para. 1; also pp. 15, 26", quote="La presidencia no reunía en mí las atribuciones ejecutivas")

ev("2026-02", "Gustale states: the board was split into two factions and Vázquez sided with Rey and Torres",
   "Gustale declara: el directorio estaba dividido en dos facciones y Vázquez se inclinó por Rey y Torres",
   "Gustale describes two camps on the board: himself, Gómez Abente and Duarte on one side, Rey and Torres on the other, with Diana Mongelós close to them but not involved in accounting or finance. He says Rey led finance, operations, accounting, risk and administration with great secrecy. He says that in early 2026 he asked Vázquez to give Duarte and Gómez Abente a larger role in finance and liquidity, which never happened, and that in late February 2026 Vázquez replaced Duarte with Torres on the New York bond roadshow. " + UNV_EN + " " + PI3_EN,
   "Gustale describe dos bandos en el directorio: él, Gómez Abente y Duarte por un lado, y Rey y Torres por otro, con Diana Mongelós cercana a ellos pero sin intervenir en lo contable ni financiero. Dice que Rey lideraba finanzas, operaciones, contabilidad, riesgos y administración con mucho hermetismo. Afirma que a inicios de 2026 pidió a Vázquez dar más participación a Duarte y Gómez Abente en finanzas y liquidez, lo que nunca ocurrió, y que a fines de febrero de 2026 Vázquez reemplazó a Duarte por Torres en el road show de bonos en Nueva York. " + UNV_ES + " " + PI3_ES,
   [G, GA, DUA, REY, TOR, MON, MV, UB], 21, "p. 21, para. 1 (second half)", quote="el gobierno corporativo del Banco estaba claramente dividido en dos")

ev("2026-12-01", "Gustale states: Rey and Torres ran the monthly closings and the finances of the whole group",
   "Gustale declara: Rey y Torres manejaban los cierres mensuales y las finanzas de todo el grupo",
   "Gustale says all Grupo Vázquez companies reported to Rey and through him to Vázquez, and that Rey (as group CEO) and Torres (as group CFO) ran the finances of the group and its companies, including ITTI, Wepa, Upay, Ueno Bank, Ueno Seguros, the brokerage and Vinanzas. He says that, as far as he knows, only Rey and Torres, with Vázquez, planned and executed each month-end accounting close of the group and of the bank, in Vázquez's office, and that he, Duarte and Gómez Abente never took part. He says Rey admitted to him being the scheme's 'ideologue and executor'. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que todas las empresas del Grupo Vázquez reportaban a Rey y, a través de él, a Vázquez, y que Rey (CEO del grupo) y Torres (CFO del grupo) manejaban las finanzas del grupo y sus empresas, entre ellas ITTI, Wepa, Upay, Ueno Bank, Ueno Seguros, la casa de bolsa y Vinanzas. Afirma que, hasta donde sabe, solo Rey y Torres, junto con Vázquez, planificaban y ejecutaban el cierre contable mensual del grupo y del banco, en la oficina de Vázquez, y que ni él, ni Duarte, ni Gómez Abente participaban. Dice que Rey le confesó ser 'ideólogo y ejecutor' del esquema. " + UNV_ES + " " + PI3_ES,
   [REY, TOR, MV, GV, ITTI, REDISA, REDIPRO, UB, "org:ueno-seguros", "org:ueno-casa-de-bolsa", VIN], 22, "p. 22, para. 1", quote="fue el ideólogo y ejecutor")

ev("2026-12-01", "Gustale states: the general manager, internal audit and the external auditor did not act as a check",
   "Gustale declara: la gerencia general, la auditoría interna y la auditoría externa no funcionaron como control",
   "Gustale says the general manager, who should have filtered everything sent to the board, did not exercise that role and answered to Rey, Torres and Vázquez, and that internal audit and internal control also failed. He says the external auditor, PwC, never objected to the loans, overdrafts or investments, and that only Rey and Torres dealt with PwC; after the discovery, he says, Rey argued that PwC had reviewed all files without observations. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que el gerente general, que debía filtrar todo lo que llegaba al directorio, no ejercía ese rol y respondía a Rey, Torres y Vázquez, y que también fallaron la auditoría interna y el control interno. Afirma que la auditora externa, PwC, nunca objetó los créditos, sobregiros ni inversiones, y que solo Rey y Torres trataban con PwC; descubierto el problema, dice, Rey argumentó que PwC había revisado todas las carpetas sin observaciones. " + UNV_ES + " " + PI3_ES,
   [REY, TOR, MV, UB], 23, "p. 23, para. 1", quote="La relación con PwC la manejaban únicamente Julio Rey y Mariana Torres",
   note="The general manager is named in the record; he has no entity in the graph and is not named here.")

ev("2026-12-01", "Gustale states: he approved loans on favourable 'decision sheets'; amounts later grew without board approval",
   "Gustale declara: aprobaba créditos sobre 'hojas de decisión' favorables; los montos crecieron luego sin aprobación del directorio",
   "Gustale says the information he received to approve a loan was the 'Hoja de Decisión' prepared by the commercial and risk areas and general management, always with an explicit favourable recommendation. He says many initial amounts were later increased through supplementary disbursements or overdrafts that he, Duarte, Gómez Abente and Mongelós did not approve. He says he has well-founded grounds to presume the files were prepared in the first months of 2026 at the request of Rey and Torres by bank officers answering to them, and he asks that the risk manager be called as a witness. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que la información que recibía para aprobar un crédito era la 'Hoja de Decisión' preparada por las áreas comercial y de riesgos y la gerencia general, siempre con recomendación favorable expresa. Afirma que muchos montos iniciales aumentaron luego con desembolsos suplementarios o sobregiros que ni él, ni Duarte, ni Gómez Abente, ni Mongelós aprobaron. Dice tener la presunción fundada de que las carpetas se prepararon en los primeros meses de 2026 a pedido de Rey y Torres por funcionarios que les respondían, y pide que se cite como testigo a la gerente de riesgos. " + UNV_ES + " " + PI2_ES,
   [G, DUA, GA, MON, REY, TOR, UB], 23, "p. 23 last para. - p. 24 para. 1", quote="Aumentaban con desembolsos suplementarios o sobregiros que ya no aprobábamos",
   note="The bank officers he names are not named here.")

ev("2026-12-01", "Gustale states: Rey told him Franede was an unrelated investors' vehicle to buy landmark properties",
   "Gustale declara: Rey le dijo que Franede era un vehículo de inversores no vinculado para comprar inmuebles emblemáticos",
   "Gustale says he asked Rey about Franede and was told it was a company through which businessmen would buy and redevelop the former Hotel Chaco and the Bar Nacional building, and that it was not a related party. He says a loan of about USD 9,000,000 to buy such valuable properties did not seem odd to him. He says it was a project Rey ran with Vázquez, according to what both told him. " + UNV_EN + " Rey and Vázquez are presumed innocent.",
   "Gustale dice que preguntó a Rey por Franede y este le explicó que era una sociedad con la que unos empresarios comprarían y pondrían en valor el ex Hotel Chaco y el edificio del Bar Nacional, y que no era vinculada. Afirma que un crédito de unos USD 9.000.000 para comprar inmuebles tan valiosos no le pareció llamativo. Dice que era un proyecto que Rey llevaba adelante con Vázquez, según lo que ambos le dijeron. " + UNV_ES + " Rey y Vázquez se presumen inocentes.",
   [REY, MV, "org:franede", UB], 24, "p. 24, para. 1 (second half)", quote="No me pareció llamativo un crédito de unos 9 millones de USD",
   amount=9000000, cur="USD")

ev("2026-12-01", "Gustale states: intercompany transfers were made first and contracts drawn up afterwards to justify them",
   "Gustale declara: las transferencias entre empresas se hacían primero y luego se redactaban contratos para justificarlas",
   "Gustale says Rey, Torres and their team first made or ordered transfers between companies and then asked the legal departments of ITTI or Grupo Vázquez to produce service or software contracts to justify them. He says the compliance committee raised alerts over payments to Wepa and Upay that someone tried to cover with backdated documents, and that he instructed the compliance manager to file suspicious-transaction reports with SEPRELAD if the alerts could not be closed. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que Rey, Torres y su equipo primero hacían u ordenaban transferencias entre sociedades y luego pedían a los departamentos legales de ITTI o del Grupo Vázquez que prepararan contratos de servicios o de software para justificarlas. Afirma que en el Comité de Cumplimiento saltaron alertas por pagos a Wepa y Upay que se intentaron cubrir con documentos antedatados, y que instruyó al gerente de cumplimiento a presentar reportes de operaciones sospechosas a la SEPRELAD si las alertas no podían cerrarse. " + UNV_ES + " " + PI2_ES,
   [REY, TOR, ITTI, GV, REDISA, REDIPRO, "auth:seprelad", UB], 25, "p. 24 last para. - p. 25 para. 1", quote="simulando alguna prestación de servicios")

ev("2026-12-01", "Gustale states: the 'Delirio colectivo' liquidity report was sent only to Rey and Torres",
   "Gustale declara: el informe de liquidez 'Delirio colectivo' fue enviado solo a Rey y Torres",
   "Gustale says the document called 'Delirio colectivo' on the bank's liquidity was sent by staff member Lucca de Barba only to Rey and Torres. He offers it as an example of how information was kept from the other directors. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que el documento denominado 'Delirio colectivo' sobre la liquidez del banco fue remitido por el funcionario Lucca de Barba únicamente a Rey y Torres. Lo ofrece como ejemplo de cómo se ocultaba información a los demás directores. " + UNV_ES + " " + PI2_ES,
   [REY, TOR, "person:lucca-de-barba", UB], 25, "p. 25, para. 1", quote="remitido por el funcionario Lucca de Barba únicamente a Julio Rey")

ev("2026-12-01", "Gustale states: he signed only initial credit lines; later overdrafts and increases were made without his knowledge",
   "Gustale declara: firmó solo las líneas de crédito iniciales; los sobregiros y ampliaciones posteriores se hicieron sin su conocimiento",
   "Gustale says he recalls signing initial credit lines, the start of the commercial relationship and for reasonable amounts, for Mowi, Grupo M, Hendy, Tuiu, Aimé, Franede and Grupo Berilo; he does not think he signed GSR's first operation and does not recall authorising Nuevo Mundo or Nubicom. He says the team led by Rey and Torres then loaded these companies' accounts with overdrafts, advances and credits far beyond their repayment capacity, after which money went to ITTI, Vinanzas and others. He does not deny his signatures but denies they extend to amounts, increases or destinations he did not authorise. " + UNV_EN + " " + PI2_EN,
   "Gustale dice recordar haber firmado líneas de crédito iniciales, el inicio de la relación comercial y por montos razonables, de Mowi, Grupo M, Hendy, Tuiu, Aimé, Franede y Grupo Berilo; cree no haber firmado la primera operación de GSR y no recuerda haber autorizado Nuevo Mundo ni Nubicom. Afirma que luego el equipo dirigido por Rey y Torres sobrecargó las cuentas de esas empresas con sobregiros, adelantos y acreditaciones muy superiores a su capacidad de repago, y que el dinero fue después a ITTI, Vinanzas y otros. No niega sus firmas, pero niega que se extiendan a importes, ampliaciones o destinos que no autorizó. " + UNV_ES + " " + PI2_ES,
   [G, REY, TOR, "org:mowi", "org:grupo-m", "org:grupo-hendy", "org:tuiu", "org:aime", "org:franede", "org:grupo-berilo", "org:gsr", "org:nuevo-mundo-entertainment", "org:nubicom", ITTI, VIN],
   26, "p. 25 para. 1 (end) - p. 26 para. 1", quote="niego que esa firma pueda extenderse a importes, ampliaciones o destinos")

ev("2026-08", "Gustale states: a Nubicom loan of about USD 70 million was approved without three directors' knowledge and half went to ITTI",
   "Gustale declara: un crédito a Nubicom de unos USD 70 millones se aprobó sin conocimiento de tres directores y la mitad fue a ITTI",
   "Gustale says Vázquez, Rey and Torres did not inform them of a Nubicom loan with a disbursement of about USD 70,000,000; he was told Nubicom was not related because it belonged to an Argentine company, and he threatened to resign if the project went ahead. He says the BCP, once informed, required the exposure to be frozen at USD 37,000,000. He says that at the end of August 2026 he learned only about USD 35,000,000 had gone to Nubicom and the rest to ITTI, and that the exposure was then cut to about USD 35,000,000. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que Vázquez, Rey y Torres no les informaron de un crédito a Nubicom con un desembolso de unos USD 70.000.000; le aseguraron que Nubicom no era vinculada porque pertenecía a una sociedad argentina, y amenazó con renunciar si el proyecto seguía. Afirma que el BCP, informado, exigió congelar la exposición en USD 37.000.000. Dice que a fines de agosto de 2026 supo que solo unos USD 35.000.000 fueron a Nubicom y el resto a ITTI, y que luego la exposición se redujo a unos USD 35.000.000. " + UNV_ES + " " + PI3_ES,
   ["org:nubicom", MV, REY, TOR, ITTI, G, GA, DUA, BCP, UB], 27, "p. 26 last para. - p. 27 para. 2", quote="solo unos 35 millones se destinaron efectivamente a Nubicom",
   amount=70000000, cur="USD")

ev("2026-08", "Gustale states: part of the Nuevo Mundo, GSR and Grupo Berilo loans went to Vinanzas",
   "Gustale declara: parte de los créditos de Nuevo Mundo, GSR y Grupo Berilo fue a Vinanzas",
   "Gustale says he did not authorise or know of a loan of about USD 35,000,000 to Nuevo Mundo, of which only about USD 25,000,000 went to its port project; he says the rest went to Vinanzas as fixed-income instruments (IRFs) or temporary investments, which Vinanzas used to raise cash and buy the bad portfolio inherited from Visión Banco. He says that in August 2026 they learned the same scheme was used with GSR and Grupo Berilo, and that in September the Superintendency told the directors of credit weaknesses at Nuevo Mundo, GSR, Nubicom and Grupo Berilo. He says a person trusted by Rey and Torres must have authorised the transfers. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que no autorizó ni conocía un crédito de unos USD 35.000.000 a Nuevo Mundo, del cual solo unos USD 25.000.000 fueron a su proyecto portuario; afirma que el resto fue a Vinanzas como instrumentos de renta fija (IRF) o inversiones temporales, con los que Vinanzas hacía caja y compraba la cartera mala heredada de Visión Banco. Dice que en agosto de 2026 supieron que se usó el mismo esquema con GSR y Grupo Berilo, y que en septiembre la Superintendencia informó a los directores de debilidades crediticias en Nuevo Mundo, GSR, Nubicom y Grupo Berilo. Afirma que tuvo que ser una persona de confianza de Rey y Torres quien autorizara las transferencias. " + UNV_ES + " " + PI2_ES,
   ["org:nuevo-mundo-entertainment", "org:gsr", "org:grupo-berilo", "org:nubicom", VIN, "org:vision-banco", REY, TOR, SIB], 27, "p. 27 para. 2 - p. 28 para. 1", quote="Yo no autoricé ese préstamo ni sabía que existía",
   amount=35000000, cur="USD")

ev("2026-12-01", "Gustale states: from June to October more files with the same pattern emerged, including about USD 40 million from Office Design to ITTI",
   "Gustale declara: de junio a octubre aparecieron más carpetas con el mismo patrón, incluidos unos USD 40 millones de Office Design a ITTI",
   "Gustale says that between August and October 2026 the directors learned of further files with the same anomalies (Match, Model, Office Design, Nuevo Mundo, GSR and Grupo Berilo): only part of each loan went to its stated purpose and the rest was used, on Rey's and Torres's instructions, to pay obligations of Grupo Vázquez and ITTI, salaries, software licences and cashback. He says Office Design 'paid' about USD 40,000,000 to ITTI for a supposed software supply. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que entre agosto y octubre de 2026 los directores conocieron otras carpetas con las mismas anomalías (Match, Model, Office Design, Nuevo Mundo, GSR y Grupo Berilo): solo una parte de cada crédito se aplicó al destino declarado y el resto se usó, por instrucciones de Rey y Torres, para pagar obligaciones del Grupo Vázquez y de ITTI, salarios, licencias de software y reintegros. Afirma que Office Design 'pagó' unos USD 40.000.000 a ITTI por una supuesta provisión de software. " + UNV_ES + " " + PI2_ES,
   ["org:office-design", ITTI, "org:match-sa", "org:model", "org:nuevo-mundo-entertainment", "org:gsr", "org:grupo-berilo", GV, REY, TOR], 28, "p. 28, para. 1", quote="solo una parte se aplicó realmente al destino del crédito",
   amount=40000000, cur="USD", note="The person he says ran Office Design is not named here.")

ev("2026-02", "Gustale states: Rey and Torres put more than USD 100 million of the bank's money into Wepa and Upay without board approval",
   "Gustale declara: Rey y Torres invirtieron más de USD 100 millones del banco en Wepa y Upay sin aprobación del directorio",
   "Gustale says that in a month-end close, without consulting the board and, as they claimed, with Vázquez's consent, Rey and Torres raised the bank's investments account and put more than USD 100,000,000 into Redisa (Wepa) and Redipro (Upay). He says he and Gómez Abente found out in February 2026 while reviewing accounts for an investor presentation, and that Torres told them the investment could be undone within 12 months without provisions. He says this caused a strong internal dispute. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que en un cierre contable, sin consultar al directorio y, según alegaron, con la anuencia de Vázquez, Rey y Torres inflaron la cuenta de inversiones del banco y destinaron más de USD 100.000.000 a Redisa (Wepa) y Redipro (Upay). Afirma que él y Gómez Abente lo descubrieron en febrero de 2026 al revisar partidas para una presentación a inversores, y que Torres les dijo que la inversión podía deshacerse en 12 meses sin constituir previsiones. Dice que esto generó una fuerte disputa interna. " + UNV_ES + " " + PI3_ES,
   [REY, TOR, MV, UB, REDISA, REDIPRO, G, GA], 28, "p. 28 para. 1 (end) - p. 29 para. 1", quote="destinaron más de 100 millones de USD a invertir en dos sociedades",
   amount=100000000, cur="USD")

ev("2026-12-01", "Gustale states: Rey and Torres also ran the finances of the group insurer and brokerage",
   "Gustale declara: Rey y Torres también manejaban las finanzas de la aseguradora y la casa de bolsa del grupo",
   "Gustale says all financial, accounting and administrative matters of Ueno Seguros went through Rey and Torres, who pressed the insurer's president to invest in fixed-income instruments and real estate, and that the brokerage's general manager followed Rey's and Vázquez's guidelines. He offers the insurer's president as a witness. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que todo lo financiero, contable y administrativo de Ueno Seguros pasaba por Rey y Torres, que presionaban al presidente de la aseguradora para invertir en instrumentos de renta fija e inmuebles, y que el gerente general de la casa de bolsa seguía los lineamientos de Rey y de Vázquez. Ofrece como testigo al presidente de la aseguradora. " + UNV_ES + " " + PI3_ES,
   [REY, TOR, MV, "org:ueno-seguros", "org:ueno-casa-de-bolsa"], 29, "p. 29, para. 1", quote="todo lo financiero, contable y administrativo de la aseguradora")

ev("2025-12", "Gustale states: a credit-card fee was raised without notice on Torres's and Rey's orders, and he had it refunded",
   "Gustale declara: se subió una comisión de tarjetas sin aviso por orden de Torres y Rey, y él ordenó devolverla",
   "Gustale says that in the last week of 2025 the bank's regulatory manager reported that, on Torres's and Rey's orders and reportedly at Vázquez's request, the monthly credit-card maintenance fee had been raised from PYG 17,000 to PYG 25,000 without the 45 days' notice and without updating the published fee schedule, overcharging PYG 8,000 to about 600,000 cardholders. He says Torres told him she acted on Vázquez's instructions, and that he ordered the amounts refunded. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que en la última semana de 2025 el gerente normativo del banco informó que, por órdenes de Torres y Rey y según ellos por pedido de Vázquez, el costo mensual de mantenimiento de tarjetas de crédito subió de Gs. 17.000 a Gs. 25.000 sin el aviso de 45 días ni la actualización del tarifario, cobrando Gs. 8.000 de más a unos 600.000 tarjetahabientes. Afirma que Torres le dijo que actuó por instrucciones de Vázquez y que él ordenó devolver los montos. " + UNV_ES + " " + PI3_ES,
   [TOR, REY, MV, G, UB], 29, "p. 29, para. 1 (second half)", quote="de Gs. 17.000 a Gs. 25.000 por mes")

ev("2026-12-01", "Gustale states how, in his view, the mechanism worked: nominee owners, good-faith approvals, then large overdrafts",
   "Gustale declara cómo, a su juicio, funcionaba el mecanismo: dueños de fachada, aprobaciones de buena fe y luego grandes sobregiros",
   "Gustale says that, in his judgement, Rey, Torres and their team planned the scheme under pressure from and with the consent of Vázquez: companies were created or reused with nominee shareholders and directors; credit lines were approved in good faith by uninvolved directors on favourable commercial and risk reports; then Rey and Torres, directly or through others, authorised large overdrafts and extra disbursements; and the companies sent most of the money to ITTI, which paid staff, licences and debts to spare costs for the bank and the financial group. He lists Tuiu, Franede, Aimé, Mowi, Grupo M, Hendy, Office Design, Grupo Berilo, Nubicom, GSR, Henrici, Match, Model, Nuevo Mundo, Dataforge and Kasas. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que, a su juicio, Rey, Torres y su equipo planificaron el esquema con la presión y anuencia de Vázquez: se crearon o usaron sociedades con accionistas y directores de fachada; las líneas de crédito se aprobaban de buena fe por directores no involucrados sobre informes favorables de Comercial y Riesgos; luego Rey y Torres, por sí o por terceros, autorizaban grandes sobregiros y desembolsos adicionales; y las empresas remitían la mayor parte a ITTI, que pagaba personal, licencias y deudas para ahorrar costos al banco y al ecosistema financiero. Enumera Tuiu, Franede, Aimé, Mowi, Grupo M, Hendy, Office Design, Grupo Berilo, Nubicom, GSR, Henrici, Match, Model, Nuevo Mundo, Dataforge y Kasas. " + UNV_ES + " " + PI3_ES,
   [REY, TOR, MV, ITTI, VIN, "org:tuiu", "org:franede", "org:aime", "org:mowi", "org:grupo-m", "org:grupo-hendy", "org:office-design", "org:grupo-berilo", "org:nubicom", "org:gsr", "org:henrici", "org:match-sa", "org:model", "org:nuevo-mundo-entertainment", "org:dataforge", "org:kasas-propiedades"],
   30, "p. 30, para. 1", quote="Se crearon o se usaron sociedades que controlaban administrativa y financieramente",
   note="'Kasas' mapped to org:kasas-propiedades.")

ev("2026", "Gustale states: Rey and Torres decided on their own to treat several borrowers as no longer related",
   "Gustale declara: Rey y Torres decidieron por su cuenta tratar a varias prestatarias como ya no vinculadas",
   "Gustale says that at some point in 2026, without consulting him, Duarte, Gómez Abente or Mongelós, Rey and Torres, as he understands with the risk manager's help, decided to treat Mowi, Hendy, Office Design, Aimé and Tuiu as unrelated on the ground that they had been 'sold' to third parties. He says Torres defended this in June, arguing the new owners no longer belonged to the group and should not count towards the 20% lending limit. He calls the interpretation untenable under arts. 46 and 47 of the General Banking Law and says the same team that classified the companies later executed the transfers. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que en algún momento de 2026, sin consultarle a él, a Duarte, a Gómez Abente ni a Mongelós, Rey y Torres, según entiende con ayuda de la gerente de riesgos, resolvieron tratar a Mowi, Hendy, Office Design, Aimé y Tuiu como no vinculadas porque habían sido 'vendidas' a terceros. Afirma que Torres sostuvo esa posición en junio, alegando que los nuevos dueños ya no pertenecían al grupo y no debían computarse para el límite del 20%. Califica la interpretación de insostenible según los arts. 46 y 47 de la Ley General de Bancos y dice que el mismo equipo que calificó a las empresas ejecutó luego los movimientos. " + UNV_ES + " " + PI2_ES,
   [REY, TOR, "org:mowi", "org:grupo-hendy", "org:office-design", "org:aime", "org:tuiu", UB], 31, "p. 30 last para. - p. 31 para. 1", quote="Esa interpretación es insostenible a la luz de los artículos 46",
   note="The persons he says were presented as new owners are not named here.")

ev("2026-12-01", "Gustale states: ITTI was used as a cost centre that subsidised the bank and loss-making group units",
   "Gustale declara: ITTI se usó como centro de costos que subsidiaba al banco y a unidades deficitarias del grupo",
   "Gustale says ITTI, the group's largest company, did much of the bank's technology work as an outsourcer; he estimates that at the peak about 2,000 ITTI staff worked for the bank and its financial group and that about 80% of ITTI's billing came from the bank or Grupo Vázquez. His deduction is that Rey and Torres, under pressure from Vázquez according to them, funded borrowers so they would pay ITTI, which then paid salaries, licences, sponsorships and cashback, making loss-making units look profitable. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que ITTI, la mayor empresa del grupo, hacía gran parte del trabajo tecnológico del banco como tercerizada; estima que en el pico unas 2.000 personas de ITTI trabajaban para el banco y su ecosistema financiero y que cerca del 80% de su facturación provenía del banco o del Grupo Vázquez. Deduce que Rey y Torres, presionados por Vázquez según ellos, fondeaban a prestatarias para que pagaran a ITTI, que a su vez pagaba salarios, licencias, auspicios y reintegros, haciendo parecer rentables a unidades deficitarias. " + UNV_ES + " " + PI3_ES,
   [ITTI, REY, TOR, MV, UB, GV], 31, "pp. 31-33", quote="subsidiaba las unidades de negocio que aún no eran rentables",
   note="The staff and billing estimates are on p. 32, read from the OCR text only.")

ev("2026-12-01", "Gustale states: Vinanzas issued IRFs and used the cash to buy Visión Banco's legacy portfolio",
   "Gustale declara: Vinanzas emitía IRF y usaba la caja para comprar la cartera heredada de Visión Banco",
   "Gustale says Vinanzas, a collections company, issued fixed-income instruments (IRFs) to the borrower companies and used the cash to buy the bank's portfolio, especially the bad loans inherited from Visión Banco that the BCP-approved 2024 feasibility plan deferred over 20 years; he says this halved the 'uncollectable' portfolio and was done without the other directors' knowledge. He says Carlos Impagliatelli told him Rey and Torres ran Vinanzas's finances and that he did not know of the IRFs bought by Nuevo Mundo, GSR and Grupo Berilo. " + UNV_EN + " " + PI2_EN,
   "Gustale dice que Vinanzas, una casa de cobranzas, emitía instrumentos de renta fija (IRF) a favor de las prestatarias y con esa caja compraba cartera del banco, sobre todo la cartera morosa heredada de Visión Banco que el plan de factibilidad aprobado por el BCP en 2024 difería a 20 años; afirma que así se redujo en un 50% la cartera 'incobrable', sin conocimiento de los demás directores. Dice que Carlos Impagliatelli le contó que Rey y Torres manejaban las finanzas de Vinanzas y que él no sabía de los IRF comprados por Nuevo Mundo, GSR y Grupo Berilo. " + UNV_ES + " " + PI2_ES,
   [VIN, "org:vision-banco", BCP, IMP, REY, TOR, "org:nuevo-mundo-entertainment", "org:gsr", "org:grupo-berilo", UB], 33, "p. 33, para. 1 (second half)", quote="Plan de Factibilidad que el Directorio del BCP aprobó en 2024")

ev("2026-12-01", "Gustale states: Vázquez said he knew nothing but admitted urging staff to do 'whatever is necessary'",
   "Gustale declara: Vázquez dijo no saber nada pero admitió instar a hacer 'lo que sea necesario'",
   "Gustale says Vázquez always maintained he knew nothing and had given Rey absolute powers, but admitted more than once that his policy was to push constantly for 'whatever is necessary' to meet the bank's and group's targets. He says Vázquez also complained that many people had pressed him to sponsor things. Gustale asks prosecutors to establish whether any of the money ended up in Grupo Vázquez dividends. " + UNV_EN + " Vázquez is presumed innocent.",
   "Gustale dice que Vázquez siempre sostuvo que no sabía nada y que había dado facultades absolutas a Rey, pero que le reconoció más de una vez que su política era instar a hacer 'lo que sea necesario' para alcanzar las metas del banco y del grupo. Afirma que Vázquez también se quejó de que mucha gente lo presionó para auspiciar. Gustale pide que se determine si parte del dinero terminó en dividendos del Grupo Vázquez. " + UNV_ES + " Vázquez se presume inocente.",
   [MV, REY, GV], 33, "p. 33 last para. - p. 34 para. 1", quote="Miguel Vázquez siempre sostuvo que no sabía nada")

ev("2026-12-01", "Gustale states: Rey told him nobody kept the money; it paid sponsorships, cashback and salaries",
   "Gustale declara: Rey le dijo que nadie se quedó con el dinero; pagó auspicios, reintegros y salarios",
   "Gustale says Rey told him nobody 'took' the money: it was spent and 'reinvested', partly on sponsorship obligations (the World Rally Championship, football qualifiers and the World Cup through the APF, motor-racing drivers, the Olympic Committee and football clubs) paid by ITTI or Grupo Vázquez with Ueno Bank as the named sponsor. He says Rey also told him customer cashback cost almost USD 10,000,000 a month and group salaries USD 15,000,000 to 20,000,000 a month. " + UNV_EN + " Rey is presumed innocent.",
   "Gustale dice que Rey le contó que nadie se 'llevó' el dinero: se gastó y 'reinvirtió', en parte en obligaciones de patrocinio (el Campeonato Mundial de Rally, las eliminatorias y el Mundial de fútbol vía la APF, pilotos de automovilismo, el Comité Olímpico y clubes de fútbol) pagadas por ITTI o el Grupo Vázquez con Ueno Bank como patrocinador visible. Afirma que Rey también le dijo que los reintegros costaban casi USD 10.000.000 al mes y los salarios del grupo entre USD 15.000.000 y 20.000.000 al mes. " + UNV_ES + " Rey se presume inocente.",
   [REY, ITTI, GV, UB], 34, "p. 34, para. 1 (middle)", quote="nadie se llevó ese dinero",
   note="The named racing driver is a private person and is left out.")

ev("2026-06-19", "Gustale states: on 19 June 2026 three directors recorded their lack of knowledge and asked Vázquez for an indemnity letter",
   "Gustale declara: el 19 de junio de 2026 tres directores dejaron constancia de su desconocimiento y pidieron a Vázquez una carta de indemnidad",
   "Gustale says that on 19 June 2026 at 11:00 he, Duarte and Gómez Abente recorded in writing that they had not been informed of the operations of eleven companies (see the annex note), and demanded from Vázquez the removal of Rey and Torres. He says they asked Vázquez, as majority shareholder of Grupo Vázquez and U Holdings, for an indemnity letter, which he says Vázquez agreed to sign. He says he asked the compliance manager to report the operations with related companies to SEPRELAD as suspicious. " + UNV_EN + " " + PI3_EN,
   "Gustale dice que el 19 de junio de 2026 a las 11:00 él, Duarte y Gómez Abente dejaron constancia escrita de que no habían sido informados de las operaciones de once sociedades (ver la nota anexa) y exigieron a Vázquez la remoción de Rey y Torres. Afirma que pidieron a Vázquez, como accionista mayoritario del Grupo Vázquez y de U Holdings, una carta de indemnidad, que según él Vázquez aceptó suscribir. Dice que pidió al gerente de cumplimiento reportar como sospechosas ante la SEPRELAD las operaciones con vinculadas. " + UNV_ES + " " + PI3_ES,
   [G, DUA, GA, MV, REY, TOR, "org:u-holdings", "auth:seprelad", UB], 35, "p. 35, para. 1", quote="una carta compromiso de indemnidad")

ev("2026-06", "Gustale states: the BCP's top officials knew of the operations from June and directed the corrective measures",
   "Gustale declara: las autoridades del BCP conocieron las operaciones desde junio y dirigieron las medidas correctivas",
   "Gustale says the corrective measures were demanded and supervised by the BCP: the removal of Rey and Torres, transfers of property in lieu of payment, asset sales, fresh capital and a change of controlling shareholder. He says the directors met weekly, then fortnightly, with Superintendent Holger Insfrán, BCP board members Liana Caballero, Marco Aurelio González and Miguel Ángel Mora and legal manager Aldo Rodríguez, and that BCP president Carlos Carvallo, the board and the Superintendent knew of the questioned operations from at least late June 2026. He says the BCP board also demanded that Vázquez resign. This is Gustale's unverified account; the officials named are charged in a related case. Insfrán, Caballero, González, Mora, Rodríguez, Carvallo and Vázquez are presumed innocent.",
   "Gustale dice que las medidas correctivas fueron exigidas y supervisadas por el BCP: la remoción de Rey y Torres, la dación en pago de inmuebles, la venta de activos, la búsqueda de capital fresco y el cambio de accionista controlante. Afirma que los directores se reunían semanalmente, luego cada 15 días, con el Superintendente Holger Insfrán, los miembros del directorio del BCP Liana Caballero, Marco Aurelio González y Miguel Ángel Mora y el gerente jurídico Aldo Rodríguez, y que el presidente del BCP Carlos Carvallo, el directorio y el Superintendente conocían las operaciones cuestionadas al menos desde fines de junio de 2026. Dice que el directorio del BCP exigió también la renuncia de Vázquez. Es la versión no verificada de Gustale; los funcionarios nombrados están imputados en una causa conexa. Insfrán, Caballero, González, Mora, Rodríguez, Carvallo y Vázquez se presumen inocentes.",
   [BCP, SIB, INSF, LIANA, MAG, MORA, ALDO, CARV, MV, G, DUA, GA, UB], 36, "p. 36, para. 1; p. 37, para. 1", quote="Desde junio, los directivos del BCP tuvieron pleno conocimiento del problema")

ev("2026-06", "Gustale states: about USD 100 million of property was handed over to cancel the Tuiu, Franede and Aimé loans",
   "Gustale declara: se entregaron inmuebles por unos USD 100 millones para cancelar los créditos de Tuiu, Franede y Aimé",
   "Gustale says the figure first put to the directors was about USD 300,000,000 of 'questionable' loans, which seemed manageable given Grupo Vázquez's assets. He says property worth about USD 100,000,000 was then transferred to the bank in lieu of payment to cancel the Tuiu, Franede and Aimé loans, to the Superintendency's satisfaction, and that from July to October 2026 they tried to sell Grupo Vázquez properties and business units to repay the other questioned loans. " + UNV_EN,
   "Gustale dice que la cifra inicial que se les presentó fue de unos USD 300.000.000 en créditos 'cuestionables', manejable dados los activos del Grupo Vázquez. Afirma que luego se entregaron al banco inmuebles por unos USD 100.000.000 en dación en pago para cancelar los créditos de Tuiu, Franede y Aimé, a satisfacción de la Superintendencia, y que de julio a octubre de 2026 intentaron vender inmuebles y unidades de negocio del Grupo Vázquez para repagar los demás créditos cuestionados. " + UNV_ES,
   [GV, UB, "org:tuiu", "org:franede", "org:aime", SIB, G, DUA, GA], 37, "p. 37, para. 1 (second half)", quote="inmuebles por unos 100 millones de USD en dación en pago",
   amount=100000000, cur="USD")

ev("2026-06", "Gustale states: the Superintendent demanded the Mowi, Grupo M and Hendy loans 'disappear', so they were sold to Vinanzas",
   "Gustale declara: el Superintendente exigió que los créditos de Mowi, Grupo M y Hendy 'desaparecieran', y se vendieron a Vinanzas",
   "Gustale says the Superintendent of Banks gave the three directors only a few days to get the Mowi, Grupo M and Hendy loans off the bank's books 'however possible', and did not object when told they would be sold to Vinanzas, which was done in four or five business days. He says Vinanzas raised the cash by selling other, genuine loans to Satec, HD Invest, Factopar and Sagaz, to which the bank had lent according to their capacity, so the three borrowers' risk left Ueno and there was no indirect financing. He says the Superintendent later said he was 'not comfortable' with how Vinanzas was funded, and that the BCP opened an administrative proceeding, which the bank contested. This is Gustale's unverified account; Insfrán is presumed innocent.",
   "Gustale dice que el Superintendente de Bancos dio a los tres directores pocos días para sacar 'como sea' los créditos de Mowi, Grupo M y Hendy del banco, y no objetó cuando le dijeron que se venderían a Vinanzas, lo que se hizo en cuatro o cinco días hábiles. Afirma que Vinanzas obtuvo la caja vendiendo otra cartera real a Satec, HD Invest, Factopar y Sagaz, a las que el banco prestó según su capacidad, de modo que el riesgo de las tres deudoras salió de Ueno y no hubo financiación indirecta. Dice que luego el Superintendente manifestó que 'no estaba cómodo' con el fondeo de Vinanzas y que el BCP abrió un sumario administrativo, que el banco contestó. Es la versión no verificada de Gustale; Insfrán se presume inocente.",
   [INSF, SIB, VIN, "org:mowi", "org:grupo-m", "org:grupo-hendy", "org:satec", "org:hd-invest", "org:factopar", G, DUA, GA, UB],
   38, "p. 38, para. 2 - p. 39, para. 1", quote="no me importa cómo, no quiero que esas operaciones sigan",
   note="Quoted words are Gustale's account of what the Superintendent said. Sagaz has no entity in the graph. On the same page he says the board also approved a loan to Galadriel on the technical areas' file.")

ev("2026-09", "Gustale states: the Superintendency asked for weaker files to be strengthened; Nuevo Mundo was downgraded",
   "Gustale declara: la Superintendencia pidió reforzar las carpetas débiles; Nuevo Mundo fue reclasificada",
   "Gustale says the Superintendency asked the bank to strengthen the other questioned files with guarantees, appraisals, cash-flow projections and pledged equipment, which he says was done for Nuevo Mundo and Nubicom. He says the supervisor nevertheless required Nuevo Mundo to be moved to risk category 3, meaning almost USD 3,000,000 of provisions, and that from September 2026 attention centred on Nuevo Mundo, Nubicom and GSR. " + UNV_EN,
   "Gustale dice que la Superintendencia pidió reforzar las demás carpetas cuestionadas con garantías, tasaciones, flujos de caja y equipos prendados, lo que según él se hizo en Nuevo Mundo y Nubicom. Afirma que aun así el supervisor exigió pasar Nuevo Mundo a categoría 3, con casi USD 3.000.000 de previsiones, y que desde septiembre de 2026 la atención se centró en Nuevo Mundo, Nubicom y GSR. " + UNV_ES,
   [SIB, "org:nuevo-mundo-entertainment", "org:nubicom", "org:gsr", UB], 39, "p. 39, para. 1 (second half)", quote="teníamos que registrar casi 3 millones de USD en previsiones",
   amount=3000000, cur="USD", note="The guarantors he names are not named here.")

ev("2026-10-30", "Gustale states: he announced his resignation on 30 October 2026 after the BCP had asked him to stay",
   "Gustale declara: anunció su renuncia el 30 de octubre de 2026 tras haberle pedido el BCP que se quedara",
   "Gustale says that when he raised resigning, BCP president Carlos Carvallo told him to stay because the BCP board trusted him and his departure would cause a run. He says that on Friday 30 October 2026 he told Vázquez and the BCP president he would resign on Monday 2 November because he could no longer bear BCP pressure over something he had not done. He says he did not resign in June because of the risk of a run, his colleagues' requests, the BCP's trust and because he did not yet know the size of the problem, then put at about USD 300,000,000. " + UNV_EN + " Carvallo is presumed innocent.",
   "Gustale dice que cuando planteó renunciar, el presidente del BCP Carlos Carvallo le dijo que siguiera porque el directorio del BCP confiaba en él y su salida provocaría una corrida. Afirma que el viernes 30 de octubre de 2026 comunicó a Vázquez y al presidente del BCP que renunciaría el lunes 2 de noviembre, porque ya no toleraba la presión del BCP por algo que no hizo. Dice que no renunció en junio por el riesgo de corrida, el pedido de sus colegas, la confianza del BCP y porque aún no conocía la dimensión del problema, entonces estimado en unos USD 300.000.000. " + UNV_ES + " Carvallo se presume inocente.",
   [G, CARV, BCP, MV, GA, DUA, UB], 40, "p. 40, paras. 1-2; p. 43", quote="presentaría mi renuncia el lunes 2 de noviembre",
   note="A passage on his own health in this section is deliberately left out.")

ev("2026-11-02", "Gustale states: the BCP abandoned a 90-day regularisation plan and ordered resolution on an external auditors' report",
   "Gustale declara: el BCP abandonó un plan de regularización de 90 días y dispuso la resolución sobre un informe de auditores externos",
   "Gustale says that after mass withdrawals in mid-October 2026, prompted by WhatsApp rumours, the BCP told the bank's representatives on 30 October to present a 90-day plan to restore the legal reserves used, and the plan was submitted. He says the BCP sent external auditors over that weekend, and on 2 November wrote off ten selected files as uncollectable although they were current, taking solvency below 50% and ordering resolution. He considers this irregular: a third party's opinion produced in 48 hours, no chance for the bank to respond, and notice given at 3 a.m. " + UNV_EN,
   "Gustale dice que tras retiros masivos a mediados de octubre de 2026, motivados por rumores de WhatsApp, el BCP pidió el 30 de octubre a los representantes del banco un plan de 90 días para devolver los encajes legales usados, y el plan se presentó. Afirma que el BCP envió auditores externos ese fin de semana y el 2 de noviembre castigó como incobrables diez carpetas seleccionadas aunque estaban al día, bajando la solvencia por debajo del 50% y ordenando la resolución. Considera irregular la actuación: un dictamen de un tercero en 48 horas, sin descargo de la entidad e informado a las 3 de la madrugada. " + UNV_ES,
   [BCP, SIB, UB, G], 41, "p. 40 last para. - p. 41 para. 2", quote="Considero que esa actuación fue irregular")

ev("2026-12-01", "Gustale states: he asks prosecutors to identify who loaded and approved each overdraft and transfer",
   "Gustale declara: pide a la Fiscalía identificar quién cargó y aprobó cada sobregiro y transferencia",
   "Gustale asks prosecutors to identify the system users and token holders who loaded and approved each overdraft, advance and transfer to ITTI, Vinanzas and others, to compare the original approvals with later balances, and to establish what ITTI gave in return, how Vinanzas's IRFs were issued, and whether any money paid dividends. He asks that the 19 June 2026 record, compliance-committee minutes, suspicious-transaction reports, original decision sheets and the spreadsheet Torres produced in June 2026 be added to the file. He says he never meant to harm the bank or its savers, kept his own savings at the bank and made no early withdrawals.",
   "Gustale pide a la Fiscalía identificar a los usuarios del sistema y titulares de token que cargaron y aprobaron cada sobregiro, adelanto y transferencia a ITTI, Vinanzas y otros, comparar las aprobaciones originales con los saldos posteriores, y determinar qué contraprestación dio ITTI, cómo se emitieron los IRF de Vinanzas y si el dinero pagó dividendos. Pide incorporar el acta del 19 de junio de 2026, las actas del Comité de Cumplimiento, los reportes de operaciones sospechosas, las hojas de decisión originales y la planilla que Torres presentó en junio de 2026. Dice que nunca quiso perjudicar al banco ni a los ahorristas, que tenía sus ahorros en el banco y que no hizo retiros anticipados.",
   [G, ITTI, VIN, TOR, UB], 41, "p. 41 last para. - p. 43", quote="¿Quién autorizó en el Banco los sobregiros, adelantos o acreditaciones",
   note="The requests on pp. 42-43 were read from the OCR text only. Family details on p. 43 are left out.")

ev("2026-12-01", "Gustale states: the BCP kept 8 to 20 supervisors permanently inside the bank",
   "Gustale declara: el BCP tenía entre 8 y 20 supervisores permanentes dentro del banco",
   "In a closing addition, Gustale says the central bank had between 8 and 20 people permanently at the bank supervising all risks, because the bank was systemically important.",
   "En un agregado final, Gustale dice que el Banco Central tenía entre 8 y 20 personas permanentemente en el banco supervisando todos los riesgos, por el carácter sistémico de la entidad.",
   [BCP, UB], 44, "p. 44, para. 1", quote="entre 8 a 20 personas permanentemente en el banco")

ev("2026-12-01", "Gustale's lawyer files the directors' 19 June 2026 note and Gustale's hand-drawn diagram",
   "El abogado de Gustale agrega la nota de los directores del 19 de junio de 2026 y un diagrama manuscrito de Gustale",
   "Defence lawyer José Miguel Fernández Zacur adds to the record a copy of the electronically signed note mentioned in the statement and a drawing in Gustale's own hand of how the triangulations worked, plus two filings proposing evidence to test the statement. The act closed at 11:30 after reading and ratification.",
   "El abogado defensor José Miguel Fernández Zacur agrega una copia de la nota con firmas electrónicas mencionada en la declaración y un dibujo de puño y letra de Gustale sobre el funcionamiento de las triangulaciones, además de dos escritos proponiendo diligencias. El acto se cerró a las 11:30 tras su lectura y ratificación.",
   ["person:jose-miguel-fernandez-zacur", G], 44, "p. 44, para. 2", quote="un dibujo de puño y letra de mi defendido")

ev("2026-12-01", "Gustale states, in a hand-drawn diagram, how he believes the scheme worked",
   "Gustale declara, en un diagrama manuscrito, cómo cree que funcionaba el esquema",
   "Gustale's own sketch, headed 'illustrative chart of the scheme', places Miguel Vázquez, 'majority shareholder' of Grupo Vázquez, at the top under the label 'Instigador ???' with his own question marks, and Rey and Torres below as 'intellectual and material authors', each with a list of collaborators (bank and group staff, not named here). A central bubble of borrowers (Tuiu, Franede, Aimé, Mowi, Grupo M, Hendy, Office Design, Grupo Berilo, Nubicom, GSR, Henrici, Match, Model, Nuevo Mundo, Dataforge, Kasas) links to three numbered steps: (1) credit lines granted on favourable reports, marked as regular good-faith acts of the board; (2) overdrafts and disbursements of huge amounts made 'irregularly' by Rey and Torres, annotated '¿Dolo?' and 'without the knowledge or authorisation of directors Gustale, Duarte, Gómez [Abente] or Mongelós'; (3) transfers to ITTI, which paid staff and licences for the financial group, and to Vinanzas, which issued IRFs and bought Visión Banco's regulatory portfolio. It is his drawing, not evidence; " + PI3_EN,
   "El propio croquis de Gustale, titulado 'gráfico ilustrativo del esquema', ubica arriba a Miguel Vázquez, 'accionista mayoritario' del Grupo Vázquez, bajo el rótulo 'Instigador ???' con sus propios signos de interrogación, y debajo a Rey y Torres como 'autores intelectuales y materiales', cada uno con una lista de colaboradores (personal del banco y del grupo, no nombrados aquí). Una burbuja central de prestatarias (Tuiu, Franede, Aimé, Mowi, Grupo M, Hendy, Office Design, Grupo Berilo, Nubicom, GSR, Henrici, Match, Model, Nuevo Mundo, Dataforge, Kasas) se une a tres pasos numerados: (1) líneas de crédito otorgadas sobre informes favorables, marcadas como actuaciones regulares de buena fe del directorio; (2) sobregiros y desembolsos por montos siderales hechos 'de forma irregular' por Rey y Torres, anotados '¿Dolo?' y 'sin conocimiento ni autorización de los directores Gustale, Duarte, Gómez [Abente] ni Mongelós'; (3) transferencias a ITTI, que pagaba personal y licencias del ecosistema financiero, y a Vinanzas, que emitía IRF y compraba la cartera regulatoria de Visión Banco. Es su dibujo, no una prueba; " + PI3_ES,
   [G, MV, REY, TOR, ITTI, VIN, "org:vision-banco", "org:tuiu", "org:franede", "org:aime", "org:mowi", "org:grupo-m", "org:grupo-hendy", "org:office-design", "org:grupo-berilo", "org:nubicom", "org:gsr", "org:henrici", "org:match-sa", "org:model", "org:nuevo-mundo-entertainment", "org:dataforge", "org:kasas-propiedades"],
   45, "p. 45, whole page (handwritten, rotated)", quote="Instigador ???", conf="medium",
   note="Handwritten and rotated 90 degrees; main labels clear, small print partly uncertain. The sketch also writes an executive's name under ITTI and under Vinanzas; not reproduced. Page 46 is a faint, crossed-out pencil draft and is not used.")

ev("2026-06-19", "Gustale states (annex): note of 19 June 2026 by three directors that they were not informed of eleven credit operations",
   "Gustale declara (anexo): nota del 19 de junio de 2026 de tres directores de que no fueron informados de once operaciones de crédito",
   "The annexed note, made under art. 91 of the BCP Organic Law 489/95 as amended by Law 6104/18, is dated Asunción, 19 June 2026, 11:00. In it Diego Duarte, Alejandro Gómez Abente and Gustale state they were not duly informed of the credit operations with Franede, Mowi, Tuiu, Grupo M, Grupo Hendy, AIME, Dataforge, Henrici, Match, Model and Office Design, had no full knowledge of their existence or scope, and had received no prior warnings, and they ask that this be recorded with certified digital signatures to disclaim responsibility. The digital-signature stamps on p. 48 are dated 22 June 2026 (Gustale, Gómez Abente) and 23 June 2026 (Duarte).",
   "La nota anexa, hecha bajo el art. 91 de la Ley 489/95 Orgánica del BCP modificada por la Ley 6104/18, está fechada en Asunción el 19 de junio de 2026 a las 11:00. En ella Diego Duarte, Alejandro Gómez Abente y Gustale manifiestan que no fueron debidamente informados de las operaciones crediticias con Franede, Mowi, Tuiu, Grupo M, Grupo Hendy, AIME, Dataforge, Henrici, Match, Model y Office Design, que no tenían conocimiento acabado de su existencia ni alcance y que no recibieron alertas previas, y piden que conste con firma digital certificada para deslindar responsabilidades. Los sellos de firma digital de la p. 48 llevan fecha 22 de junio de 2026 (Gustale, Gómez Abente) y 23 de junio de 2026 (Duarte).",
   [G, DUA, GA, UB, BCP, "org:franede", "org:mowi", "org:tuiu", "org:grupo-m", "org:grupo-hendy", "org:aime", "org:dataforge", "org:henrici", "org:match-sa", "org:model", "org:office-design"],
   47, "pp. 47-48", quote="no habían tenido conocimiento acabado, ni directa ni indirectamente",
   note="The OCR reads 'directa mi indirectamente'; the image reads 'ni directa ni indirectamente'. The note is dated 19 June; the signature stamps 22-23 June 2026; the statement (p. 15) says the digital signatures cannot be antedated or postdated.")
used_pages.add(48)

# ---------------- sources: one per page used
sources = [{"id": "src:gustale-acta-p%02d" % p, "kind": "record", "outlet": "Ministerio Público", "title": TITLE,
            "date": "2026-12-01", "url": "", "page": p} for p in sorted(used_pages)]

# ---------------- checks and write
ents = set()
for f in os.listdir(OUT):
    if f.endswith(".entities.jsonl"):
        for l in open(os.path.join(OUT, f), encoding="utf-8"):
            if l.strip():
                ents.add(json.loads(l)["id"])
editorial = {"person:holger-insfran", "person:carlos-carvallo"}   # SPEC ids described by build_graph.EDITORIAL_ENTITIES
missing = sorted({p for e in events for p in e["parties"] if p not in ents and p not in editorial})
assert not missing, missing
srcids = {s["id"] for s in sources}
banned = ["Redes", "Franco", "Orrego", "Gadea", "Soledad", "Ayala", "Insúa", "Maidana", "Dami", "Linares", "Cofman", "Colman",
          "Boccia", "Yanho", "Belli", "Bracho", "Berea", "Barrios", "Codas", "Riera", "Gros", "Duerksen", "Nogués", "Sosa",
          "Renna", "Galeano", "Cristaldo", "Méndez", "Waldo", "Algorta", "Astigarraga", "Angulo", "Gayol", "Godoy", "Pizurno",
          "Gloria", "Vargas", "Urdapilleta", "pastillas", "depresión", "depression", "Juanchi", "2479821", "2.479.821", "López Moreira", "Lopez Moreira"]
for e in events:
    assert e["prov"]["source"] in srcids, e["id"]
    blob = json.dumps(e, ensure_ascii=False)
    for b in banned:
        assert b not in blob, (e["id"], b)
for kind, rows in (("sources", sources), ("events", events)):
    with open(os.path.join(OUT, "gus.%s.jsonl" % kind), "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("gus: %d sources, %d events" % (len(sources), len(events)))
