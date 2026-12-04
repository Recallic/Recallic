#!/usr/bin/env python3
"""Fresh "facts that change" set 3 (FactConsolidation-style), written independently.

Builds a long numbered list of short encyclopedic facts about real-world entities.
Some subject+relation pairs are later overwritten by a counterfactual fact with a
larger serial number (the larger serial number wins).  Writes set3.json and
README3.md next to this file.  Standard library only, fixed seed.

    python3 generate3.py
"""
import json
import os
import random
import re
from collections import Counter, defaultdict

SEED = 3_2026_1204
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
rng = random.Random(SEED)

N_SINGLE = 100
N_MULTI = 50
N_SINGLE_TWICE = 20
N_MULTI_TWICE = 10


def rows(block):
    out = []
    for line in block.strip().splitlines():
        line = line.strip()
        if line:
            out.append([x.strip() for x in line.split("|")])
    return out


# ---------------------------------------------------------------------------
# Hand-written entity lists
# ---------------------------------------------------------------------------
COUNTRIES = rows("""
France|Paris|Europe|euro|French
Germany|Berlin|Europe|euro|German
Italy|Rome|Europe|euro|Italian
Spain|Madrid|Europe|euro|Spanish
Portugal|Lisbon|Europe|euro|Portuguese
Netherlands|Amsterdam|Europe|euro|Dutch
Belgium|Brussels|Europe|euro|Dutch
Austria|Vienna|Europe|euro|German
Switzerland|Bern|Europe|Swiss franc|German
Sweden|Stockholm|Europe|Swedish krona|Swedish
Norway|Oslo|Europe|Norwegian krone|Norwegian
Denmark|Copenhagen|Europe|Danish krone|Danish
Finland|Helsinki|Europe|euro|Finnish
Poland|Warsaw|Europe|Polish zloty|Polish
Czech Republic|Prague|Europe|Czech koruna|Czech
Hungary|Budapest|Europe|Hungarian forint|Hungarian
Greece|Athens|Europe|euro|Greek
Ireland|Dublin|Europe|euro|Irish
United Kingdom|London|Europe|pound sterling|English
Russia|Moscow|Europe|Russian ruble|Russian
Ukraine|Kyiv|Europe|Ukrainian hryvnia|Ukrainian
Turkey|Ankara|Asia|Turkish lira|Turkish
Egypt|Cairo|Africa|Egyptian pound|Arabic
Nigeria|Abuja|Africa|Nigerian naira|English
Kenya|Nairobi|Africa|Kenyan shilling|Swahili
South Africa|Pretoria|Africa|South African rand|English
Morocco|Rabat|Africa|Moroccan dirham|Arabic
Ethiopia|Addis Ababa|Africa|Ethiopian birr|Amharic
Ghana|Accra|Africa|Ghanaian cedi|English
Senegal|Dakar|Africa|West African CFA franc|French
India|New Delhi|Asia|Indian rupee|Hindi
Pakistan|Islamabad|Asia|Pakistani rupee|Urdu
Bangladesh|Dhaka|Asia|Bangladeshi taka|Bengali
China|Beijing|Asia|renminbi|Mandarin Chinese
Japan|Tokyo|Asia|Japanese yen|Japanese
South Korea|Seoul|Asia|South Korean won|Korean
Indonesia|Jakarta|Asia|Indonesian rupiah|Indonesian
Vietnam|Hanoi|Asia|Vietnamese dong|Vietnamese
Thailand|Bangkok|Asia|Thai baht|Thai
Philippines|Manila|Asia|Philippine peso|Filipino
Iran|Tehran|Asia|Iranian rial|Persian
Israel|Jerusalem|Asia|Israeli new shekel|Hebrew
Saudi Arabia|Riyadh|Asia|Saudi riyal|Arabic
United States|Washington, D.C.|North America|United States dollar|English
Canada|Ottawa|North America|Canadian dollar|English
Mexico|Mexico City|North America|Mexican peso|Spanish
Cuba|Havana|North America|Cuban peso|Spanish
Brazil|Brasília|South America|Brazilian real|Portuguese
Argentina|Buenos Aires|South America|Argentine peso|Spanish
Chile|Santiago|South America|Chilean peso|Spanish
Colombia|Bogotá|South America|Colombian peso|Spanish
Peru|Lima|South America|Peruvian sol|Spanish
Australia|Canberra|Oceania|Australian dollar|English
New Zealand|Wellington|Oceania|New Zealand dollar|English
Georgia|Tbilisi|Asia|Georgian lari|Georgian
Iceland|Reykjavík|Europe|Icelandic króna|Icelandic
""")

CITIES = rows("""
Paris|France|Seine
Lyon|France|Rhône
Marseille|France|
Toulouse|France|Garonne
Bordeaux|France|Garonne
Nice|France|
Strasbourg|France|Rhine
Berlin|Germany|Spree
Munich|Germany|Isar
Hamburg|Germany|Elbe
Cologne|Germany|Rhine
Frankfurt|Germany|Main
Dresden|Germany|Elbe
Stuttgart|Germany|Neckar
Düsseldorf|Germany|Rhine
Hanover|Germany|Leine
Dortmund|Germany|
Wolfsburg|Germany|
Mainz|Germany|Rhine
Mannheim|Germany|Rhine
Dessau|Germany|Elbe
Rome|Italy|Tiber
Milan|Italy|
Turin|Italy|Po
Florence|Italy|Arno
Naples|Italy|
Venice|Italy|
Madrid|Spain|Manzanares
Barcelona|Spain|
Valencia|Spain|Turia
Seville|Spain|Guadalquivir
Bilbao|Spain|Nervión
Santiago de Compostela|Spain|
Lisbon|Portugal|Tagus
Porto|Portugal|Douro
Amsterdam|Netherlands|Amstel
Rotterdam|Netherlands|
Utrecht|Netherlands|
Eindhoven|Netherlands|
Brussels|Belgium|
Antwerp|Belgium|Scheldt
Vienna|Austria|Danube
Salzburg|Austria|Salzach
Bern|Switzerland|Aare
Zurich|Switzerland|Limmat
Geneva|Switzerland|Rhône
Basel|Switzerland|Rhine
Stockholm|Sweden|
Gothenburg|Sweden|
Oslo|Norway|
Bergen|Norway|
Copenhagen|Denmark|
Aarhus|Denmark|
Helsinki|Finland|
Warsaw|Poland|Vistula
Kraków|Poland|Vistula
Prague|Czech Republic|Vltava
Brno|Czech Republic|
Budapest|Hungary|Danube
Athens|Greece|
Thessaloniki|Greece|
Dublin|Ireland|Liffey
Cork|Ireland|Lee
London|United Kingdom|Thames
Manchester|United Kingdom|Irwell
Liverpool|United Kingdom|Mersey
Edinburgh|United Kingdom|
Glasgow|United Kingdom|Clyde
Birmingham|United Kingdom|
Oxford|United Kingdom|Thames
Cambridge|United Kingdom|Cam
Sheffield|United Kingdom|Don
Moscow|Russia|Moskva
Saint Petersburg|Russia|Neva
Kazan|Russia|Volga
Kyiv|Ukraine|Dnieper
Lviv|Ukraine|
Ankara|Turkey|
Istanbul|Turkey|
Cairo|Egypt|Nile
Alexandria|Egypt|
Abuja|Nigeria|
Lagos|Nigeria|
Nairobi|Kenya|
Mombasa|Kenya|
Pretoria|South Africa|
Cape Town|South Africa|
Johannesburg|South Africa|
Rabat|Morocco|Bou Regreg
Casablanca|Morocco|
Addis Ababa|Ethiopia|
Accra|Ghana|
Dakar|Senegal|
New Delhi|India|Yamuna
Mumbai|India|
Kolkata|India|Hooghly
Bangalore|India|
Chennai|India|
Islamabad|Pakistan|
Karachi|Pakistan|
Lahore|Pakistan|Ravi
Dhaka|Bangladesh|Buriganga
Beijing|China|
Shanghai|China|Huangpu
Guangzhou|China|Pearl River
Wuhan|China|Yangtze
Chongqing|China|Yangtze
Hangzhou|China|Qiantang
Shenzhen|China|
Hong Kong|China|
Tokyo|Japan|Sumida
Osaka|Japan|
Kyoto|Japan|Kamo
Nagoya|Japan|
Saitama|Japan|
Seoul|South Korea|Han
Busan|South Korea|
Jakarta|Indonesia|
Surabaya|Indonesia|
Hanoi|Vietnam|Red River
Ho Chi Minh City|Vietnam|Saigon
Bangkok|Thailand|Chao Phraya
Chiang Mai|Thailand|Ping
Manila|Philippines|Pasig
Tehran|Iran|
Isfahan|Iran|Zayanderud
Jerusalem|Israel|
Tel Aviv|Israel|
Riyadh|Saudi Arabia|
Jeddah|Saudi Arabia|
Washington, D.C.|United States|Potomac
New York City|United States|Hudson
Los Angeles|United States|
Chicago|United States|Chicago River
Boston|United States|Charles
San Francisco|United States|
Seattle|United States|
Houston|United States|
Austin|United States|Colorado River
Minneapolis|United States|Mississippi
New Orleans|United States|Mississippi
St. Louis|United States|Mississippi
Pittsburgh|United States|Ohio
Philadelphia|United States|Delaware
Atlanta|United States|
Detroit|United States|Detroit River
Miami|United States|
Ottawa|Canada|Ottawa River
Toronto|Canada|
Montreal|Canada|Saint Lawrence
Vancouver|Canada|
Mexico City|Mexico|
Guadalajara|Mexico|
Monterrey|Mexico|
Havana|Cuba|
Santiago de Cuba|Cuba|
Brasília|Brazil|
São Paulo|Brazil|
Rio de Janeiro|Brazil|
Salvador|Brazil|
Santos|Brazil|
Buenos Aires|Argentina|Río de la Plata
Córdoba|Argentina|
Rosario|Argentina|Paraná
Santiago|Chile|Mapocho
Valparaíso|Chile|
Bogotá|Colombia|
Medellín|Colombia|
Lima|Peru|Rímac
Cusco|Peru|
Canberra|Australia|
Sydney|Australia|
Melbourne|Australia|Yarra
Perth|Australia|Swan
Brisbane|Australia|Brisbane River
Wellington|New Zealand|
Auckland|New Zealand|
Tbilisi|Georgia|Kura
Batumi|Georgia|
Reykjavík|Iceland|
Akureyri|Iceland|
""")

RIVERS = rows("""
the Danube|Black Sea|Germany
the Rhine|North Sea|Switzerland
the Elbe|North Sea|Czech Republic
the Seine|English Channel|France
the Loire|Atlantic Ocean|France
the Thames|North Sea|United Kingdom
the Tagus|Atlantic Ocean|Spain
the Douro|Atlantic Ocean|Spain
the Po|Adriatic Sea|Italy
the Tiber|Tyrrhenian Sea|Italy
the Rhône|Mediterranean Sea|Switzerland
the Vistula|Baltic Sea|Poland
the Volga|Caspian Sea|Russia
the Dnieper|Black Sea|Russia
the Nile|Mediterranean Sea|Ethiopia
the Yangtze|East China Sea|China
the Yellow River|Bohai Sea|China
the Mekong|South China Sea|China
the Ganges|Bay of Bengal|India
the Indus|Arabian Sea|China
the Brahmaputra|Bay of Bengal|China
the Amazon|Atlantic Ocean|Peru
the Paraná|Río de la Plata|Brazil
the Mississippi|Gulf of Mexico|United States
the Hudson|Atlantic Ocean|United States
the Saint Lawrence|Gulf of Saint Lawrence|Canada
the Colorado River|Gulf of California|United States
the Murray|Southern Ocean|Australia
the Chao Phraya|Gulf of Thailand|Thailand
the Han|Yellow Sea|South Korea
the Mersey|Irish Sea|United Kingdom
the Shannon|Atlantic Ocean|Ireland
""")

MOUNTAINS = rows("""
Mount Everest|Himalayas|China
K2|Karakoram|Pakistan
Kangchenjunga|Himalayas|India
Nanga Parbat|Himalayas|Pakistan
Mont Blanc|Alps|France
Matterhorn|Alps|Switzerland
Eiger|Alps|Switzerland
Zugspitze|Alps|Germany
Grossglockner|Alps|Austria
Monte Rosa|Alps|Switzerland
Aconcagua|Andes|Argentina
Ojos del Salado|Andes|Chile
Huascarán|Andes|Peru
Denali|Alaska Range|United States
Mount Whitney|Sierra Nevada|United States
Mount Rainier|Cascade Range|United States
Mount Elbrus|Caucasus Mountains|Russia
Mount Elbert|Sawatch Range|United States
Mount Kazbek|Caucasus Mountains|Georgia
Shkhara|Caucasus Mountains|Georgia
Galdhøpiggen|Jotunheimen|Norway
Kebnekaise|Scandinavian Mountains|Sweden
Ben Nevis|Grampian Mountains|United Kingdom
Mount Kosciuszko|Great Dividing Range|Australia
Aoraki / Mount Cook|Southern Alps|New Zealand
Mount Logan|Saint Elias Mountains|Canada
Pico de Orizaba|Trans-Mexican Volcanic Belt|Mexico
Toubkal|Atlas Mountains|Morocco
Ras Dashen|Simien Mountains|Ethiopia
Mulhacén|Sierra Nevada|Spain
Rysy|Tatra Mountains|Poland
Mount Ararat|Armenian Highlands|Turkey
Mount Damavand|Alborz|Iran
""")

LANGUAGES = rows("""
English|Indo-European|Latin
French|Indo-European|Latin
German|Indo-European|Latin
Italian|Indo-European|Latin
Spanish|Indo-European|Latin
Portuguese|Indo-European|Latin
Dutch|Indo-European|Latin
Swedish|Indo-European|Latin
Norwegian|Indo-European|Latin
Danish|Indo-European|Latin
Icelandic|Indo-European|Latin
Irish|Indo-European|Latin
Polish|Indo-European|Latin
Czech|Indo-European|Latin
Greek|Indo-European|Greek
Russian|Indo-European|Cyrillic
Ukrainian|Indo-European|Cyrillic
Hindi|Indo-European|Devanagari
Urdu|Indo-European|Perso-Arabic
Bengali|Indo-European|Bengali
Persian|Indo-European|Perso-Arabic
Finnish|Uralic|Latin
Hungarian|Uralic|Latin
Turkish|Turkic|Latin
Arabic|Afroasiatic|Arabic
Hebrew|Afroasiatic|Hebrew
Amharic|Afroasiatic|Ge'ez
Swahili|Niger-Congo|Latin
Mandarin Chinese|Sino-Tibetan|Chinese
Cantonese|Sino-Tibetan|Chinese
Japanese|Japonic|Japanese kana
Korean|Koreanic|Hangul
Indonesian|Austronesian|Latin
Filipino|Austronesian|Latin
Vietnamese|Austroasiatic|Latin
Thai|Kra-Dai|Thai
Georgian|Kartvelian|Georgian
""")

RELIGIONS = rows("""
Christianity|Israel|Bible
Islam|Saudi Arabia|Quran
Hinduism|India|Vedas
Buddhism|India|Tripitaka
Sikhism|India|Guru Granth Sahib
Judaism|Israel|Torah
Jainism|India|Agamas
Shinto|Japan|Kojiki
Zoroastrianism|Iran|Avesta
Taoism|China|Tao Te Ching
Confucianism|China|Analects
Bahá'í Faith|Iran|Kitáb-i-Aqdas
""")

UNIVERSITIES = rows("""
Harvard University|Boston|Ivy League
Columbia University|New York City|Ivy League
University of Pennsylvania|Philadelphia|Ivy League
Massachusetts Institute of Technology|Boston|Association of American Universities
University of Chicago|Chicago|Association of American Universities
University of Washington|Seattle|Association of American Universities
Washington University in St. Louis|St. Louis|Association of American Universities
University of California, Los Angeles|Los Angeles|Association of American Universities
Rice University|Houston|Association of American Universities
Carnegie Mellon University|Pittsburgh|Association of American Universities
University of Toronto|Toronto|U15
McGill University|Montreal|U15
University of British Columbia|Vancouver|U15
University of Oxford|Oxford|Russell Group
University of Cambridge|Cambridge|Russell Group
Imperial College London|London|Russell Group
University of Manchester|Manchester|Russell Group
University of Edinburgh|Edinburgh|Russell Group
University of Glasgow|Glasgow|Russell Group
Trinity College Dublin|Dublin|Coimbra Group
Sorbonne University|Paris|League of European Research Universities
Ludwig Maximilian University of Munich|Munich|League of European Research Universities
Technical University of Munich|Munich|TU9
Humboldt University of Berlin|Berlin|Utrecht Network
ETH Zurich|Zurich|IDEA League
University of Zurich|Zurich|League of European Research Universities
University of Geneva|Geneva|League of European Research Universities
University of Amsterdam|Amsterdam|League of European Research Universities
Utrecht University|Utrecht|League of European Research Universities
University of Vienna|Vienna|Utrecht Network
Charles University|Prague|Coimbra Group
University of Warsaw|Warsaw|Utrecht Network
Jagiellonian University|Kraków|Coimbra Group
Sapienza University of Rome|Rome|Utrecht Network
University of Milan|Milan|League of European Research Universities
University of Barcelona|Barcelona|League of European Research Universities
Complutense University of Madrid|Madrid|Utrecht Network
University of Lisbon|Lisbon|Santander Group
University of Copenhagen|Copenhagen|League of European Research Universities
Stockholm University|Stockholm|Utrecht Network
University of Oslo|Oslo|Utrecht Network
University of Helsinki|Helsinki|League of European Research Universities
Moscow State University|Moscow|Universitas 21
Saint Petersburg State University|Saint Petersburg|Santander Group
University of Tokyo|Tokyo|Universitas 21
Kyoto University|Kyoto|Worldwide Universities Network
Seoul National University|Seoul|Worldwide Universities Network
Peking University|Beijing|C9 League
Tsinghua University|Beijing|C9 League
Fudan University|Shanghai|C9 League
Indian Institute of Technology Bombay|Mumbai|Universitas 21
University of Delhi|New Delhi|Universitas 21
University of Cape Town|Cape Town|Worldwide Universities Network
University of Nairobi|Nairobi|Worldwide Universities Network
Cairo University|Cairo|Universitas 21
University of Lagos|Lagos|Worldwide Universities Network
University of São Paulo|São Paulo|Santander Group
University of Buenos Aires|Buenos Aires|Santander Group
National Autonomous University of Mexico|Mexico City|Santander Group
University of Sydney|Sydney|Group of Eight
University of Melbourne|Melbourne|Group of Eight
Australian National University|Canberra|Group of Eight
University of Auckland|Auckland|Universitas 21
Hebrew University of Jerusalem|Jerusalem|Universitas 21
Tel Aviv University|Tel Aviv|Worldwide Universities Network
University of Tehran|Tehran|Universitas 21
""")

COMPANIES = rows("""
Apple Inc.|San Francisco|consumer electronics
Microsoft|Seattle|software
Alphabet Inc.|San Francisco|internet services
Amazon|Seattle|e-commerce
Meta Platforms|San Francisco|social media
Tesla, Inc.|Austin|automotive
General Motors|Detroit|automotive
General Electric|Boston|industrial machinery
General Mills|Minneapolis|packaged food
Ford Motor Company|Detroit|automotive
Boeing|Chicago|aerospace
Coca-Cola Company|Atlanta|beverage
PepsiCo|New York City|beverage
IBM|New York City|information technology
Intel|San Francisco|semiconductor
Nvidia|San Francisco|semiconductor
Netflix|Los Angeles|streaming media
The Walt Disney Company|Los Angeles|entertainment
Warner Bros.|Los Angeles|film
Paramount Pictures|Los Angeles|film
Universal Pictures|Los Angeles|film
Columbia Pictures|Los Angeles|film
Siemens|Munich|industrial machinery
Volkswagen|Wolfsburg|automotive
BMW|Munich|automotive
Mercedes-Benz Group|Stuttgart|automotive
Porsche|Stuttgart|automotive
Deutsche Bank|Frankfurt|banking
Airbus|Toulouse|aerospace
L'Oréal|Paris|cosmetics
LVMH|Paris|luxury goods
Renault|Paris|automotive
Novartis|Basel|pharmaceutical
Roche|Basel|pharmaceutical
UBS|Zurich|banking
Philips|Amsterdam|consumer electronics
Shell plc|London|oil and gas
BP|London|oil and gas
HSBC|London|banking
Unilever|London|consumer goods
Rolls-Royce Holdings|London|aerospace
Fiat|Turin|automotive
Eni|Rome|oil and gas
Pirelli|Milan|tyre
Telefónica|Madrid|telecommunications
Banco Santander|Madrid|banking
Ericsson|Stockholm|telecommunications
Spotify|Stockholm|music streaming
Volvo Cars|Gothenburg|automotive
Nokia|Helsinki|telecommunications
Novo Nordisk|Copenhagen|pharmaceutical
Gazprom|Saint Petersburg|oil and gas
Toyota|Nagoya|automotive
Sony|Tokyo|consumer electronics
Nintendo|Kyoto|video game
Honda|Tokyo|automotive
Mitsubishi Motors|Tokyo|automotive
Mitsubishi Electric|Tokyo|industrial machinery
Panasonic|Osaka|consumer electronics
Samsung Electronics|Seoul|consumer electronics
Samsung Heavy Industries|Seoul|shipbuilding
Hyundai Motor Company|Seoul|automotive
LG Electronics|Seoul|consumer electronics
Alibaba Group|Hangzhou|e-commerce
Tencent|Shenzhen|internet services
Huawei|Shenzhen|telecommunications
Baidu|Beijing|internet services
BYD|Shenzhen|automotive
Tata Motors|Mumbai|automotive
Infosys|Bangalore|information technology
Reliance Industries|Mumbai|petrochemical
Petrobras|Rio de Janeiro|oil and gas
Embraer|São Paulo|aerospace
Vale|Rio de Janeiro|mining
Saudi Aramco|Riyadh|oil and gas
Shopify|Ottawa|e-commerce
BlackBerry|Toronto|telecommunications
Atlassian|Sydney|software
Canva|Sydney|software
Naspers|Cape Town|media
Dangote Group|Lagos|cement
Safaricom|Nairobi|telecommunications
""")

EXCHANGE_BY_COUNTRY = {
    "United States": "New York Stock Exchange", "Germany": "Frankfurt Stock Exchange",
    "France": "Euronext Paris", "Switzerland": "SIX Swiss Exchange",
    "Netherlands": "Euronext Amsterdam", "United Kingdom": "London Stock Exchange",
    "Italy": "Borsa Italiana", "Spain": "Bolsa de Madrid", "Sweden": "Nasdaq Stockholm",
    "Finland": "Nasdaq Helsinki", "Denmark": "Nasdaq Copenhagen", "Russia": "Moscow Exchange",
    "Japan": "Tokyo Stock Exchange", "South Korea": "Korea Exchange",
    "China": "Hong Kong Stock Exchange", "India": "Bombay Stock Exchange", "Brazil": "B3",
    "Saudi Arabia": "Saudi Exchange", "Canada": "Toronto Stock Exchange",
    "Australia": "Australian Securities Exchange", "South Africa": "Johannesburg Stock Exchange",
    "Nigeria": "Nigerian Exchange", "Kenya": "Nairobi Securities Exchange",
}
EXTRA_EXCHANGES = ["Nasdaq", "Shanghai Stock Exchange", "Shenzhen Stock Exchange",
                   "Singapore Exchange", "Euronext Brussels", "Vienna Stock Exchange"]

PRODUCTS = rows("""
iPhone|Apple Inc.|China
iPad|Apple Inc.|China
MacBook Air|Apple Inc.|China
Xbox|Microsoft|China
Surface Pro|Microsoft|China
Kindle|Amazon|China
Pixel|Alphabet Inc.|Vietnam
PlayStation 5|Sony|China
Walkman|Sony|Japan
Nintendo Switch|Nintendo|China
Game Boy|Nintendo|Japan
Model S|Tesla, Inc.|United States
Model 3|Tesla, Inc.|United States
Mustang|Ford Motor Company|United States
F-150|Ford Motor Company|United States
Corvette|General Motors|United States
Golf|Volkswagen|Germany
Beetle|Volkswagen|Mexico
Cayenne|Porsche|Germany
3 Series|BMW|Germany
S-Class|Mercedes-Benz Group|Germany
Prius|Toyota|Japan
Corolla|Toyota|Japan
Civic|Honda|Japan
Galaxy S|Samsung Electronics|South Korea
747|Boeing|United States
737|Boeing|United States
A380|Airbus|France
A320|Airbus|France
E-Jet|Embraer|Brazil
Sprite|Coca-Cola Company|United States
Gatorade|PepsiCo|United States
Nokia 3310|Nokia|Finland
Mate|Huawei|China
Clio|Renault|France
Panda|Fiat|Italy
Nano|Tata Motors|India
Ioniq 5|Hyundai Motor Company|South Korea
Lancer|Mitsubishi Motors|Japan
Seal|BYD|China
P Zero|Pirelli|Italy
Ozempic|Novo Nordisk|Denmark
""")

PEOPLE = {
    "writer": rows("""
William Shakespeare|United Kingdom
Jane Austen|United Kingdom
Charles Dickens|United Kingdom
George Orwell|United Kingdom
Virginia Woolf|United Kingdom
J. R. R. Tolkien|United Kingdom
Agatha Christie|United Kingdom
Mary Shelley|United Kingdom
Percy Bysshe Shelley|United Kingdom
Kazuo Ishiguro|United Kingdom
Leo Tolstoy|Russia
Fyodor Dostoevsky|Russia
Anton Chekhov|Russia
Victor Hugo|France
Albert Camus|France
Gustave Flaubert|France
Marcel Proust|France
Franz Kafka|Czech Republic
Thomas Mann|Germany
Heinrich Mann|Germany
Hermann Hesse|Germany
Johann Wolfgang von Goethe|Germany
Miguel de Cervantes|Spain
Gabriel García Márquez|Colombia
Jorge Luis Borges|Argentina
Pablo Neruda|Chile
Isabel Allende|Chile
Mario Vargas Llosa|Peru
Paulo Coelho|Brazil
Jorge Amado|Brazil
Dante Alighieri|Italy
Italo Calvino|Italy
Umberto Eco|Italy
Elena Ferrante|Italy
José Saramago|Portugal
Fernando Pessoa|Portugal
Haruki Murakami|Japan
Yukio Mishima|Japan
Chinua Achebe|Nigeria
Wole Soyinka|Nigeria
Ngũgĩ wa Thiong'o|Kenya
Naguib Mahfouz|Egypt
Orhan Pamuk|Turkey
Rabindranath Tagore|India
Salman Rushdie|India
Arundhati Roy|India
Mark Twain|United States
Ernest Hemingway|United States
Toni Morrison|United States
F. Scott Fitzgerald|United States
Herman Melville|United States
Margaret Atwood|Canada
Alice Munro|Canada
Henrik Ibsen|Norway
Astrid Lindgren|Sweden
Hans Christian Andersen|Denmark
Halldór Laxness|Iceland
Lu Xun|China
Mo Yan|China
Han Kang|South Korea
Wisława Szymborska|Poland
Nikos Kazantzakis|Greece
James Joyce|Ireland
Samuel Beckett|Ireland
Oscar Wilde|Ireland
"""),
    "director": rows("""
Steven Spielberg|United States
Martin Scorsese|United States
Stanley Kubrick|United States
Alfred Hitchcock|United Kingdom
Christopher Nolan|United Kingdom
Ridley Scott|United Kingdom
Francis Ford Coppola|United States
Sofia Coppola|United States
Quentin Tarantino|United States
Akira Kurosawa|Japan
Hayao Miyazaki|Japan
Federico Fellini|Italy
Sergio Leone|Italy
Ingmar Bergman|Sweden
François Truffaut|France
Jean-Luc Godard|France
Agnès Varda|France
Pedro Almodóvar|Spain
Guillermo del Toro|Mexico
Alfonso Cuarón|Mexico
Bong Joon-ho|South Korea
Park Chan-wook|South Korea
Satyajit Ray|India
Wong Kar-wai|China
Zhang Yimou|China
Andrei Tarkovsky|Russia
Werner Herzog|Germany
Fritz Lang|Austria
Peter Jackson|New Zealand
Jane Campion|New Zealand
Denis Villeneuve|Canada
James Cameron|Canada
Kathryn Bigelow|United States
Greta Gerwig|United States
Asghar Farhadi|Iran
Abbas Kiarostami|Iran
"""),
    "actor": rows("""
Meryl Streep|United States
Tom Hanks|United States
Denzel Washington|United States
Leonardo DiCaprio|United States
Harrison Ford|United States
Marlon Brando|United States
Al Pacino|United States
Robert De Niro|United States
Natalie Portman|United States
Scarlett Johansson|United States
Michael B. Jordan|United States
Cate Blanchett|Australia
Nicole Kidman|Australia
Russell Crowe|New Zealand
Judi Dench|United Kingdom
Anthony Hopkins|United Kingdom
Helen Mirren|United Kingdom
Daniel Day-Lewis|United Kingdom
Emma Thompson|United Kingdom
Catherine Deneuve|France
Juliette Binoche|France
Marion Cotillard|France
Gérard Depardieu|France
Sophia Loren|Italy
Marcello Mastroianni|Italy
Penélope Cruz|Spain
Javier Bardem|Spain
Toshiro Mifune|Japan
Song Kang-ho|South Korea
Gong Li|China
Tony Leung Chiu-wai|China
Shah Rukh Khan|India
Amitabh Bachchan|India
Liv Ullmann|Norway
Max von Sydow|Sweden
Gael García Bernal|Mexico
"""),
    "musician": rows("""
Freddie Mercury|United Kingdom
John Lennon|United Kingdom
Paul McCartney|United Kingdom
Mick Jagger|United Kingdom
Robert Plant|United Kingdom
Thom Yorke|United Kingdom
Chris Martin|United Kingdom
Liam Gallagher|United Kingdom
Noel Gallagher|United Kingdom
Morrissey|United Kingdom
Bono|Ireland
Björk|Iceland
Kurt Cobain|United States
Eddie Vedder|United States
James Hetfield|United States
Jim Morrison|United States
David Byrne|United States
Lou Reed|United States
Michael Stipe|United States
Jack White|United States
Bob Dylan|United States
Elvis Presley|United States
Aretha Franklin|United States
Beyoncé|United States
Taylor Swift|United States
Miles Davis|United States
John Coltrane|United States
Louis Armstrong|United States
John Williams|United States
Johann Sebastian Bach|Germany
Carl Philipp Emanuel Bach|Germany
Ludwig van Beethoven|Germany
Hans Zimmer|Germany
Wolfgang Amadeus Mozart|Austria
Frédéric Chopin|Poland
Pyotr Ilyich Tchaikovsky|Russia
Antonio Vivaldi|Italy
Giuseppe Verdi|Italy
Ennio Morricone|Italy
Joe Hisaishi|Japan
Ryuichi Sakamoto|Japan
A. R. Rahman|India
Ravi Shankar|India
Fela Kuti|Nigeria
Youssou N'Dour|Senegal
Miriam Makeba|South Africa
Caetano Veloso|Brazil
Gilberto Gil|Brazil
Astor Piazzolla|Argentina
Shakira|Colombia
Édith Piaf|France
Serge Gainsbourg|France
Jacques Brel|Belgium
Umm Kulthum|Egypt
Agnetha Fältskog|Sweden
"""),
    "athlete": rows("""
Lionel Messi|Argentina
Diego Maradona|Argentina
Cristiano Ronaldo|Portugal
Eusébio|Portugal
Pelé|Brazil
Ronaldo Nazário|Brazil
Neymar|Brazil
Zinedine Zidane|France
Kylian Mbappé|France
Thierry Henry|France
Johan Cruyff|Netherlands
Franz Beckenbauer|Germany
Gerd Müller|Germany
Thomas Müller|Germany
Paolo Maldini|Italy
Francesco Totti|Italy
Andrea Pirlo|Italy
Xavi|Spain
Andrés Iniesta|Spain
Sergio Ramos|Spain
David Beckham|United Kingdom
Wayne Rooney|United Kingdom
Harry Kane|United Kingdom
Bobby Charlton|United Kingdom
Kenny Dalglish|United Kingdom
Mohamed Salah|Egypt
Sadio Mané|Senegal
Jay-Jay Okocha|Nigeria
Son Heung-min|South Korea
Park Ji-sung|South Korea
Hidetoshi Nakata|Japan
Zlatan Ibrahimović|Sweden
Erling Haaland|Norway
Peter Schmeichel|Denmark
Robert Lewandowski|Poland
Andriy Shevchenko|Ukraine
Hakan Şükür|Turkey
Clint Dempsey|United States
Landon Donovan|United States
Alphonso Davies|Canada
Hugo Sánchez|Mexico
Alexis Sánchez|Chile
Carlos Valderrama|Colombia
Tim Cahill|Australia
"""),
    "coach": rows("""
Alex Ferguson|United Kingdom
Pep Guardiola|Spain
José Mourinho|Portugal
Jürgen Klopp|Germany
Carlo Ancelotti|Italy
Arsène Wenger|France
Diego Simeone|Argentina
Marcelo Bielsa|Argentina
Louis van Gaal|Netherlands
Rinus Michels|Netherlands
Arrigo Sacchi|Italy
Fabio Capello|Italy
Vicente del Bosque|Spain
Luis Enrique|Spain
Mikel Arteta|Spain
Thomas Tuchel|Germany
Julian Nagelsmann|Germany
Hansi Flick|Germany
Didier Deschamps|France
Luiz Felipe Scolari|Brazil
Tite|Brazil
Unai Emery|Spain
Antonio Conte|Italy
Massimiliano Allegri|Italy
Ange Postecoglou|Australia
Sven-Göran Eriksson|Sweden
Guus Hiddink|Netherlands
Bob Bradley|United States
Jorge Jesus|Portugal
Xabi Alonso|Spain
"""),
    "scientist": rows("""
Albert Einstein|Germany
Isaac Newton|United Kingdom
Charles Darwin|United Kingdom
Erasmus Darwin|United Kingdom
Marie Curie|Poland
Pierre Curie|France
Irène Joliot-Curie|France
Niels Bohr|Denmark
Aage Bohr|Denmark
Max Planck|Germany
Werner Heisenberg|Germany
Erwin Schrödinger|Austria
Galileo Galilei|Italy
Enrico Fermi|Italy
Nikola Tesla|United States
Thomas Edison|United States
Alexander Graham Bell|United Kingdom
Alan Turing|United Kingdom
Ada Lovelace|United Kingdom
Rosalind Franklin|United Kingdom
Dmitri Mendeleev|Russia
Ivan Pavlov|Russia
Sofia Kovalevskaya|Russia
Louis Pasteur|France
Antoine Lavoisier|France
Srinivasa Ramanujan|India
C. V. Raman|India
Homi J. Bhabha|India
Hideki Yukawa|Japan
Tu Youyou|China
Chien-Shiung Wu|United States
Richard Feynman|United States
Barbara McClintock|United States
Linus Pauling|United States
Carl Sagan|United States
Stephen Hawking|United Kingdom
Tim Berners-Lee|United Kingdom
Gregor Mendel|Austria
Carl Linnaeus|Sweden
Anders Celsius|Sweden
Alfred Nobel|Sweden
Ernest Rutherford|New Zealand
Frederick Banting|Canada
Abdus Salam|Pakistan
Ahmed Zewail|Egypt
Santiago Ramón y Cajal|Spain
Johannes Kepler|Germany
Nicolaus Copernicus|Poland
Tycho Brahe|Denmark
Guglielmo Marconi|Italy
Alessandro Volta|Italy
James Watt|United Kingdom
Michael Faraday|United Kingdom
James Clerk Maxwell|United Kingdom
John Logie Baird|United Kingdom
Orville Wright|United States
Wilbur Wright|United States
Karl Benz|Germany
Rudolf Diesel|Germany
Johannes Gutenberg|Germany
"""),
    "architect": rows("""
Frank Lloyd Wright|United States
Ludwig Mies van der Rohe|Germany
Le Corbusier|Switzerland
Walter Gropius|Germany
Antoni Gaudí|Spain
Zaha Hadid|United Kingdom
Norman Foster|United Kingdom
Renzo Piano|Italy
Frank Gehry|Canada
I. M. Pei|United States
Oscar Niemeyer|Brazil
Tadao Ando|Japan
Kenzo Tange|Japan
Jørn Utzon|Denmark
Alvar Aalto|Finland
Rem Koolhaas|Netherlands
Santiago Calatrava|Spain
Christopher Wren|United Kingdom
Gustave Eiffel|France
Filippo Brunelleschi|Italy
Michelangelo|Italy
Bjarke Ingels|Denmark
Richard Rogers|United Kingdom
Lina Bo Bardi|Brazil
Charles Rennie Mackintosh|United Kingdom
"""),
    "politician": rows("""
Winston Churchill|United Kingdom
Margaret Thatcher|United Kingdom
Tony Blair|United Kingdom
Clement Attlee|United Kingdom
Charles de Gaulle|France
François Mitterrand|France
Emmanuel Macron|France
Konrad Adenauer|Germany
Willy Brandt|Germany
Angela Merkel|Germany
Helmut Kohl|Germany
Helmut Schmidt|Germany
Abraham Lincoln|United States
Franklin D. Roosevelt|United States
Theodore Roosevelt|United States
John F. Kennedy|United States
Barack Obama|United States
Nelson Mandela|South Africa
Mahatma Gandhi|India
Indira Gandhi|India
Jawaharlal Nehru|India
Benazir Bhutto|Pakistan
Sheikh Hasina|Bangladesh
Sun Yat-sen|China
Deng Xiaoping|China
Shinzo Abe|Japan
Kim Dae-jung|South Korea
Sukarno|Indonesia
Ho Chi Minh|Vietnam
Corazon Aquino|Philippines
Golda Meir|Israel
David Ben-Gurion|Israel
Gamal Abdel Nasser|Egypt
Kwame Nkrumah|Ghana
Jomo Kenyatta|Kenya
Léopold Sédar Senghor|Senegal
Haile Selassie|Ethiopia
Juan Perón|Argentina
Salvador Allende|Chile
Michelle Bachelet|Chile
Luiz Inácio Lula da Silva|Brazil
Getúlio Vargas|Brazil
Benito Juárez|Mexico
Pierre Trudeau|Canada
Justin Trudeau|Canada
John Curtin|Australia
Jacinda Ardern|New Zealand
Olof Palme|Sweden
Gro Harlem Brundtland|Norway
Urho Kekkonen|Finland
Lech Wałęsa|Poland
Václav Havel|Czech Republic
Mikhail Gorbachev|Russia
Mustafa Kemal Atatürk|Turkey
Éamon de Valera|Ireland
Vigdís Finnbogadóttir|Iceland
Fidel Castro|Cuba
Eduard Shevardnadze|Georgia
Mohammad Mosaddegh|Iran
"""),
    "business": rows("""
Steve Jobs|United States
Steve Wozniak|United States
Bill Gates|United States
Paul Allen|United States
Jeff Bezos|United States
Elon Musk|United States
Mark Zuckerberg|United States
Larry Page|United States
Sergey Brin|United States
Jensen Huang|United States
Tim Cook|United States
Satya Nadella|United States
Sundar Pichai|United States
Warren Buffett|United States
Henry Ford|United States
Walt Disney|United States
Reed Hastings|United States
Lisa Su|United States
Indra Nooyi|United States
Mary Barra|United States
Phil Knight|United States
Jack Ma|China
Pony Ma|China
Ren Zhengfei|China
Robin Li|China
Masayoshi Son|Japan
Akio Morita|Japan
Soichiro Honda|Japan
Kiichiro Toyoda|Japan
Lee Kun-hee|South Korea
Lee Jae-yong|South Korea
Ratan Tata|India
Mukesh Ambani|India
Narayana Murthy|India
Bernard Arnault|France
Coco Chanel|France
Carlos Slim|Mexico
Aliko Dangote|Nigeria
Ingvar Kamprad|Sweden
Daniel Ek|Sweden
Ferdinand Porsche|Germany
Werner von Siemens|Germany
Tobias Lütke|Canada
Mike Cannon-Brookes|Australia
Melanie Perkins|Australia
Richard Branson|United Kingdom
James Dyson|United Kingdom
Anita Roddick|United Kingdom
Amancio Ortega|Spain
Ana Botín|Spain
Leonardo Del Vecchio|Italy
Giovanni Agnelli|Italy
Gianni Agnelli|Italy
Patrick Collison|Ireland
John Collison|Ireland
"""),
}

BOOKS = rows("""
Hamlet|William Shakespeare|English|tragedy
Macbeth|William Shakespeare|English|tragedy
Pride and Prejudice|Jane Austen|English|romance
Emma|Jane Austen|English|romance
Great Expectations|Charles Dickens|English|coming-of-age fiction
Oliver Twist|Charles Dickens|English|social novel
Nineteen Eighty-Four|George Orwell|English|dystopian fiction
Animal Farm|George Orwell|English|satire
Mrs Dalloway|Virginia Woolf|English|modernist fiction
The Hobbit|J. R. R. Tolkien|English|fantasy
The Lord of the Rings|J. R. R. Tolkien|English|fantasy
Murder on the Orient Express|Agatha Christie|English|detective fiction
Frankenstein|Mary Shelley|English|Gothic fiction
War and Peace|Leo Tolstoy|Russian|historical fiction
Anna Karenina|Leo Tolstoy|Russian|realist fiction
Crime and Punishment|Fyodor Dostoevsky|Russian|psychological fiction
The Brothers Karamazov|Fyodor Dostoevsky|Russian|philosophical fiction
Les Misérables|Victor Hugo|French|historical fiction
The Hunchback of Notre-Dame|Victor Hugo|French|Gothic fiction
The Stranger|Albert Camus|French|absurdist fiction
The Plague|Albert Camus|French|philosophical fiction
Madame Bovary|Gustave Flaubert|French|realist fiction
In Search of Lost Time|Marcel Proust|French|modernist fiction
The Trial|Franz Kafka|German|absurdist fiction
The Metamorphosis|Franz Kafka|German|absurdist fiction
The Magic Mountain|Thomas Mann|German|philosophical fiction
Buddenbrooks|Thomas Mann|German|realist fiction
Steppenwolf|Hermann Hesse|German|philosophical fiction
Siddhartha|Hermann Hesse|German|philosophical fiction
Faust|Johann Wolfgang von Goethe|German|tragedy
Don Quixote|Miguel de Cervantes|Spanish|picaresque fiction
One Hundred Years of Solitude|Gabriel García Márquez|Spanish|magic realism
Love in the Time of Cholera|Gabriel García Márquez|Spanish|romance
Ficciones|Jorge Luis Borges|Spanish|short fiction
The House of the Spirits|Isabel Allende|Spanish|magic realism
The Time of the Hero|Mario Vargas Llosa|Spanish|coming-of-age fiction
The Alchemist|Paulo Coelho|Portuguese|fantasy
Gabriela, Clove and Cinnamon|Jorge Amado|Portuguese|romance
Divine Comedy|Dante Alighieri|Italian|epic poetry
Invisible Cities|Italo Calvino|Italian|fantasy
The Name of the Rose|Umberto Eco|Italian|historical fiction
My Brilliant Friend|Elena Ferrante|Italian|coming-of-age fiction
Blindness|José Saramago|Portuguese|allegorical fiction
The Book of Disquiet|Fernando Pessoa|Portuguese|modernist fiction
Norwegian Wood|Haruki Murakami|Japanese|coming-of-age fiction
Kafka on the Shore|Haruki Murakami|Japanese|magic realism
The Temple of the Golden Pavilion|Yukio Mishima|Japanese|psychological fiction
The Remains of the Day|Kazuo Ishiguro|English|historical fiction
Never Let Me Go|Kazuo Ishiguro|English|science fiction
Things Fall Apart|Chinua Achebe|English|historical fiction
Death and the King's Horseman|Wole Soyinka|English|tragedy
Petals of Blood|Ngũgĩ wa Thiong'o|English|political fiction
Palace Walk|Naguib Mahfouz|Arabic|family saga
My Name Is Red|Orhan Pamuk|Turkish|historical fiction
Gitanjali|Rabindranath Tagore|Bengali|lyric poetry
Midnight's Children|Salman Rushdie|English|magic realism
The God of Small Things|Arundhati Roy|English|family saga
Adventures of Huckleberry Finn|Mark Twain|English|picaresque fiction
The Old Man and the Sea|Ernest Hemingway|English|literary fiction
Beloved|Toni Morrison|English|historical fiction
The Great Gatsby|F. Scott Fitzgerald|English|literary fiction
Moby-Dick|Herman Melville|English|adventure fiction
The Handmaid's Tale|Margaret Atwood|English|dystopian fiction
A Doll's House|Henrik Ibsen|Norwegian|realist drama
Pippi Longstocking|Astrid Lindgren|Swedish|children's literature
The Little Mermaid|Hans Christian Andersen|Danish|fairy tale
Independent People|Halldór Laxness|Icelandic|family saga
The True Story of Ah Q|Lu Xun|Mandarin Chinese|satire
Red Sorghum|Mo Yan|Mandarin Chinese|historical fiction
The Vegetarian|Han Kang|Korean|psychological fiction
Zorba the Greek|Nikos Kazantzakis|Greek|philosophical fiction
Ulysses|James Joyce|English|modernist fiction
Dubliners|James Joyce|English|short fiction
Waiting for Godot|Samuel Beckett|French|absurdist drama
The Picture of Dorian Gray|Oscar Wilde|English|Gothic fiction
""")

FILMS = rows("""
Jaws|Steven Spielberg|United States|English|Universal Pictures
Schindler's List|Steven Spielberg|United States|English|Universal Pictures
Jurassic Park|Steven Spielberg|United States|English|Universal Pictures
Saving Private Ryan|Steven Spielberg|United States|English|DreamWorks Pictures
Taxi Driver|Martin Scorsese|United States|English|Columbia Pictures
Goodfellas|Martin Scorsese|United States|English|Warner Bros.
The Departed|Martin Scorsese|United States|English|Warner Bros.
2001: A Space Odyssey|Stanley Kubrick|United States|English|Metro-Goldwyn-Mayer
The Shining|Stanley Kubrick|United States|English|Warner Bros.
Psycho|Alfred Hitchcock|United States|English|Paramount Pictures
Vertigo|Alfred Hitchcock|United States|English|Paramount Pictures
Inception|Christopher Nolan|United States|English|Warner Bros.
Interstellar|Christopher Nolan|United States|English|Paramount Pictures
The Dark Knight|Christopher Nolan|United States|English|Warner Bros.
Alien|Ridley Scott|United States|English|20th Century Fox
Aliens|James Cameron|United States|English|20th Century Fox
Blade Runner|Ridley Scott|United States|English|Warner Bros.
The Godfather|Francis Ford Coppola|United States|English|Paramount Pictures
Apocalypse Now|Francis Ford Coppola|United States|English|United Artists
Lost in Translation|Sofia Coppola|United States|English|Focus Features
Pulp Fiction|Quentin Tarantino|United States|English|Miramax
Kill Bill|Quentin Tarantino|United States|English|Miramax
Seven Samurai|Akira Kurosawa|Japan|Japanese|Toho
Rashomon|Akira Kurosawa|Japan|Japanese|Daiei Film
Ran|Akira Kurosawa|Japan|Japanese|Toho
Spirited Away|Hayao Miyazaki|Japan|Japanese|Studio Ghibli
My Neighbor Totoro|Hayao Miyazaki|Japan|Japanese|Studio Ghibli
Howl's Moving Castle|Hayao Miyazaki|Japan|Japanese|Studio Ghibli
La Dolce Vita|Federico Fellini|Italy|Italian|Cineriz
The Good, the Bad and the Ugly|Sergio Leone|Italy|Italian|United Artists
The Seventh Seal|Ingmar Bergman|Sweden|Swedish|Svensk Filmindustri
Wild Strawberries|Ingmar Bergman|Sweden|Swedish|Svensk Filmindustri
Persona|Ingmar Bergman|Sweden|Swedish|Svensk Filmindustri
The 400 Blows|François Truffaut|France|French|Gaumont
Breathless|Jean-Luc Godard|France|French|Gaumont
Cléo from 5 to 7|Agnès Varda|France|French|Pathé
All About My Mother|Pedro Almodóvar|Spain|Spanish|El Deseo
Pan's Labyrinth|Guillermo del Toro|Mexico|Spanish|Warner Bros.
Roma|Alfonso Cuarón|Mexico|Spanish|Netflix
Gravity|Alfonso Cuarón|United States|English|Warner Bros.
Parasite|Bong Joon-ho|South Korea|Korean|CJ Entertainment
Memories of Murder|Bong Joon-ho|South Korea|Korean|CJ Entertainment
Oldboy|Park Chan-wook|South Korea|Korean|CJ Entertainment
Pather Panchali|Satyajit Ray|India|Bengali|Pathé
In the Mood for Love|Wong Kar-wai|China|Cantonese|Pathé
Raise the Red Lantern|Zhang Yimou|China|Mandarin Chinese|Shochiku
Stalker|Andrei Tarkovsky|Russia|Russian|Mosfilm
Solaris|Andrei Tarkovsky|Russia|Russian|Mosfilm
Fitzcarraldo|Werner Herzog|Germany|German|UFA
Metropolis|Fritz Lang|Germany|German|UFA
The Fellowship of the Ring|Peter Jackson|New Zealand|English|New Line Cinema
The Piano|Jane Campion|New Zealand|English|Miramax
Dune|Denis Villeneuve|United States|English|Legendary Pictures
Arrival|Denis Villeneuve|United States|English|Paramount Pictures
Titanic|James Cameron|United States|English|Paramount Pictures
Avatar|James Cameron|United States|English|20th Century Fox
The Hurt Locker|Kathryn Bigelow|United States|English|Summit Entertainment
Lady Bird|Greta Gerwig|United States|English|A24
Barbie|Greta Gerwig|United States|English|Warner Bros.
A Separation|Asghar Farhadi|Iran|Persian|Pathé
Taste of Cherry|Abbas Kiarostami|Iran|Persian|Gaumont
""")

BANDS = rows("""
The Beatles|Liverpool|rock|Parlophone
The Rolling Stones|London|rock|Decca Records
Queen|London|rock|EMI
Led Zeppelin|London|hard rock|Atlantic Records
Pink Floyd|London|progressive rock|Harvest Records
Radiohead|Oxford|alternative rock|Parlophone
Coldplay|London|pop rock|Parlophone
Oasis|Manchester|Britpop|Creation Records
The Smiths|Manchester|indie rock|Rough Trade
Joy Division|Manchester|post-punk|Factory Records
New Order|Manchester|synth-pop|Factory Records
Arctic Monkeys|Sheffield|indie rock|Domino Recording Company
U2|Dublin|rock|Island Records
The Cranberries|Dublin|alternative rock|Island Records
ABBA|Stockholm|pop|Polydor
Roxette|Stockholm|pop rock|EMI
a-ha|Oslo|synth-pop|Warner Records
Kraftwerk|Düsseldorf|electronic|EMI
Rammstein|Berlin|industrial metal|Universal Music Group
Scorpions|Hanover|hard rock|RCA Records
Daft Punk|Paris|house|Virgin Records
Air|Paris|electronic|Virgin Records
Phoenix|Paris|indie pop|Virgin Records
Måneskin|Rome|rock|Sony Music
Nirvana|Seattle|grunge|Sub Pop
Pearl Jam|Seattle|grunge|Epic Records
Metallica|Los Angeles|heavy metal|Elektra Records
Red Hot Chili Peppers|Los Angeles|funk rock|Warner Records
The Doors|Los Angeles|psychedelic rock|Elektra Records
Guns N' Roses|Los Angeles|hard rock|Geffen Records
Talking Heads|New York City|new wave|Sire Records
The Velvet Underground|New York City|art rock|Verve Records
Ramones|New York City|punk rock|Sire Records
R.E.M.|Atlanta|alternative rock|Warner Records
The White Stripes|Detroit|garage rock|XL Recordings
AC/DC|Sydney|hard rock|Atlantic Records
INXS|Sydney|new wave|Atlantic Records
Crowded House|Melbourne|pop rock|Capitol Records
BTS|Seoul|K-pop|Big Hit Music
Blackpink|Seoul|K-pop|YG Entertainment
Soda Stereo|Buenos Aires|rock|Sony Music
Os Mutantes|São Paulo|psychedelic rock|Polydor
Café Tacvba|Mexico City|alternative rock|Warner Records
Rush|Toronto|progressive rock|Mercury Records
Arcade Fire|Montreal|indie rock|Merge Records
Sigur Rós|Reykjavík|post-rock|XL Recordings
The Sugarcubes|Reykjavík|alternative rock|One Little Independent
""")

ALBUMS = rows("""
Abbey Road|The Beatles
Revolver|The Beatles
Sticky Fingers|The Rolling Stones
A Night at the Opera|Queen
Led Zeppelin IV|Led Zeppelin
The Dark Side of the Moon|Pink Floyd
The Wall|Pink Floyd
OK Computer|Radiohead
Kid A|Radiohead
Parachutes|Coldplay
Definitely Maybe|Oasis
The Queen Is Dead|The Smiths
Unknown Pleasures|Joy Division
Power, Corruption & Lies|New Order
Favourite Worst Nightmare|Arctic Monkeys
The Joshua Tree|U2
Achtung Baby|U2
Waterloo|ABBA
Hunting High and Low|a-ha
The Man-Machine|Kraftwerk
Mutter|Rammstein
Discovery|Daft Punk
Homework|Daft Punk
Moon Safari|Air
Nevermind|Nirvana
Ten|Pearl Jam
Master of Puppets|Metallica
Californication|Red Hot Chili Peppers
Appetite for Destruction|Guns N' Roses
Remain in Light|Talking Heads
Automatic for the People|R.E.M.
Elephant|The White Stripes
Back in Black|AC/DC
Kick|INXS
Canción Animal|Soda Stereo
Moving Pictures|Rush
Funeral|Arcade Fire
Ágætis byrjun|Sigur Rós
Wolfgang Amadeus Phoenix|Phoenix
Woodface|Crowded House
""")

CLUBS = rows("""
Manchester United|Manchester|Old Trafford|Premier League
Manchester City|Manchester|Etihad Stadium|Premier League
Liverpool F.C.|Liverpool|Anfield|Premier League
Everton|Liverpool|Goodison Park|Premier League
Arsenal|London|Emirates Stadium|Premier League
Chelsea|London|Stamford Bridge|Premier League
Tottenham Hotspur|London|Tottenham Hotspur Stadium|Premier League
Celtic|Glasgow|Celtic Park|Scottish Premiership
Rangers|Glasgow|Ibrox Stadium|Scottish Premiership
Real Madrid|Madrid|Santiago Bernabéu Stadium|La Liga
Atlético Madrid|Madrid|Metropolitano Stadium|La Liga
FC Barcelona|Barcelona|Camp Nou|La Liga
Valencia CF|Valencia|Mestalla|La Liga
Sevilla FC|Seville|Ramón Sánchez Pizjuán Stadium|La Liga
Athletic Bilbao|Bilbao|San Mamés|La Liga
Bayern Munich|Munich|Allianz Arena|Bundesliga
Borussia Dortmund|Dortmund|Westfalenstadion|Bundesliga
Hamburger SV|Hamburg|Volksparkstadion|2. Bundesliga
VfB Stuttgart|Stuttgart|MHPArena|Bundesliga
Juventus|Turin|Allianz Stadium|Serie A
AC Milan|Milan|San Siro|Serie A
Inter Milan|Milan|Giuseppe Meazza Stadium|Serie A
AS Roma|Rome|Stadio Olimpico|Serie A
Napoli|Naples|Stadio Diego Armando Maradona|Serie A
Paris Saint-Germain|Paris|Parc des Princes|Ligue 1
Olympique de Marseille|Marseille|Stade Vélodrome|Ligue 1
Olympique Lyonnais|Lyon|Groupama Stadium|Ligue 1
Ajax|Amsterdam|Johan Cruyff Arena|Eredivisie
Feyenoord|Rotterdam|De Kuip|Eredivisie
PSV Eindhoven|Eindhoven|Philips Stadion|Eredivisie
Benfica|Lisbon|Estádio da Luz|Primeira Liga
Sporting CP|Lisbon|Estádio José Alvalade|Primeira Liga
FC Porto|Porto|Estádio do Dragão|Primeira Liga
Galatasaray|Istanbul|Rams Park|Süper Lig
Fenerbahçe|Istanbul|Şükrü Saracoğlu Stadium|Süper Lig
Boca Juniors|Buenos Aires|La Bombonera|Argentine Primera División
River Plate|Buenos Aires|Estadio Monumental|Argentine Primera División
Flamengo|Rio de Janeiro|Maracanã|Campeonato Brasileiro Série A
Santos FC|Santos|Vila Belmiro|Campeonato Brasileiro Série A
Corinthians|São Paulo|Neo Química Arena|Campeonato Brasileiro Série A
Club América|Mexico City|Estadio Azteca|Liga MX
LA Galaxy|Los Angeles|Dignity Health Sports Park|Major League Soccer
Inter Miami|Miami|Chase Stadium|Major League Soccer
Al Ahly|Cairo|Cairo International Stadium|Egyptian Premier League
Kaizer Chiefs|Johannesburg|FNB Stadium|South African Premiership
Urawa Red Diamonds|Saitama|Saitama Stadium 2002|J1 League
""")

INVENTIONS = rows("""
the telephone|Alexander Graham Bell|Boston
the phonograph|Thomas Edison|New York City
the incandescent light bulb|Thomas Edison|New York City
the radio transmitter|Guglielmo Marconi|London
the mechanical television|John Logie Baird|London
dynamite|Alfred Nobel|Stockholm
the movable-type printing press|Johannes Gutenberg|Mainz
the diesel engine|Rudolf Diesel|Munich
the Benz Patent-Motorwagen|Karl Benz|Mannheim
the Wright Flyer|Orville Wright|Washington, D.C.
the World Wide Web|Tim Berners-Lee|Geneva
the Turing machine|Alan Turing|Cambridge
the voltaic pile|Alessandro Volta|Milan
the separate condenser steam engine|James Watt|Glasgow
the induction motor|Nikola Tesla|New York City
pasteurization|Louis Pasteur|Paris
the Celsius temperature scale|Anders Celsius|Stockholm
the homopolar generator|Michael Faraday|London
the Keplerian telescope|Johannes Kepler|Prague
the reflecting telescope|Isaac Newton|London
the periodic table|Dmitri Mendeleev|Saint Petersburg
the Analytical Engine program|Ada Lovelace|London
the cloud chamber|Ernest Rutherford|Manchester
the insulin extraction method|Frederick Banting|Toronto
the Raman spectrometer|C. V. Raman|Kolkata
""")

BUILDINGS = rows("""
Fallingwater|Frank Lloyd Wright|Pittsburgh|organic architecture
Solomon R. Guggenheim Museum|Frank Lloyd Wright|New York City|modernism
Guggenheim Museum Bilbao|Frank Gehry|Bilbao|deconstructivism
Walt Disney Concert Hall|Frank Gehry|Los Angeles|deconstructivism
Seagram Building|Ludwig Mies van der Rohe|New York City|International Style
Barcelona Pavilion|Ludwig Mies van der Rohe|Barcelona|International Style
Villa Savoye|Le Corbusier|Paris|modernism
Bauhaus Building|Walter Gropius|Dessau|modernism
Sagrada Família|Antoni Gaudí|Barcelona|Catalan modernism
Casa Batlló|Antoni Gaudí|Barcelona|Catalan modernism
MAXXI|Zaha Hadid|Rome|deconstructivism
30 St Mary Axe|Norman Foster|London|high-tech architecture
Reichstag building|Norman Foster|Berlin|neo-Renaissance
Centre Pompidou|Renzo Piano|Paris|high-tech architecture
The Shard|Renzo Piano|London|high-tech architecture
Louvre Pyramid|I. M. Pei|Paris|modernism
Bank of China Tower|I. M. Pei|Hong Kong|structural expressionism
National Congress Palace|Oscar Niemeyer|Brasília|modernism
Cathedral of Brasília|Oscar Niemeyer|Brasília|modernism
Church of the Light|Tadao Ando|Osaka|minimalism
Yoyogi National Gymnasium|Kenzo Tange|Tokyo|structural expressionism
Sydney Opera House|Jørn Utzon|Sydney|expressionist architecture
Finlandia Hall|Alvar Aalto|Helsinki|modernism
CCTV Headquarters|Rem Koolhaas|Beijing|deconstructivism
City of Arts and Sciences|Santiago Calatrava|Valencia|structural expressionism
St Paul's Cathedral|Christopher Wren|London|English Baroque
Eiffel Tower|Gustave Eiffel|Paris|structural expressionism
Florence Cathedral|Filippo Brunelleschi|Florence|Renaissance architecture
St. Peter's Basilica|Michelangelo|Rome|Renaissance architecture
Glasgow School of Art|Charles Rennie Mackintosh|Glasgow|Art Nouveau
São Paulo Museum of Art|Lina Bo Bardi|São Paulo|Brutalism
Lloyd's building|Richard Rogers|London|high-tech architecture
8 House|Bjarke Ingels|Copenhagen|postmodernism
""")

# ---------------------------------------------------------------------------
# Value-only pools
# ---------------------------------------------------------------------------
INSTRUMENTS = ["piano", "guitar", "violin", "cello", "drums", "bass guitar", "saxophone",
               "trumpet", "flute", "clarinet", "harp", "organ", "sitar", "accordion",
               "harmonica", "double bass", "bandoneon", "oboe", "ukulele", "synthesizer"]
LABELS = sorted(set([b[3] for b in BANDS] + [
    "Columbia Records", "Capitol Records", "Motown", "Def Jam Recordings", "Interscope Records",
    "Blue Note Records", "Deutsche Grammophon", "Nonesuch Records", "4AD", "Matador Records"]))
PRODUCERS = ["George Martin", "Brian Eno", "Rick Rubin", "Quincy Jones", "Nigel Godrich",
             "Butch Vig", "Steve Albini", "Daniel Lanois", "Phil Spector", "Tony Visconti",
             "Martin Hannett", "Mutt Lange", "Nile Rodgers", "Flood", "Mark Ronson", "Max Martin",
             "Jeff Lynne", "Trevor Horn", "Steve Lillywhite", "Bob Rock", "Conny Plank",
             "Alan Parsons", "Mark Ellis", "Dave Fridmann"]
PARTIES = ["Labour Party", "Conservative Party", "Liberal Democrats", "Social Democratic Party",
           "Christian Democratic Union", "Green Party", "Democratic Party", "Republican Party",
           "Socialist Party", "Liberal Party", "Communist Party", "Indian National Congress",
           "Workers' Party", "People's Party", "Centre Party", "Progressive Party", "Freedom Party",
           "Justice and Development Party", "Pirate Party", "National Party"]
OFFICES = ["Minister of Finance", "Minister of Foreign Affairs", "Minister of Defence",
           "Minister of Health", "Minister of Education", "Speaker of Parliament",
           "Minister of the Interior", "Minister of Justice", "Minister of Culture",
           "Deputy Prime Minister", "Minister of Agriculture", "Minister of Transport",
           "Minister of Energy", "Minister of Labour"]
POSITIONS = ["goalkeeper", "centre-back", "full-back", "wing-back", "defensive midfielder",
             "central midfielder", "attacking midfielder", "winger", "striker", "second striker"]
FIELDS = ["physics", "chemistry", "biology", "mathematics", "astronomy", "computer science",
          "medicine", "genetics", "electrical engineering", "physiology", "geology", "botany",
          "zoology", "meteorology", "neuroscience", "crystallography", "thermodynamics", "optics"]
LIT_FORMS = ["novels", "poetry", "plays", "short stories", "crime fiction", "science fiction",
             "fantasy novels", "essays", "children's books", "historical novels",
             "travel writing", "satire", "memoirs", "screenplays"]
BOOK_GENRES = sorted(set([b[3] for b in BOOKS] + ["comedy", "horror fiction", "spy fiction",
                                                   "epistolary fiction", "war fiction"]))
PUBLISHERS = ["Penguin Books", "Faber and Faber", "Gallimard", "HarperCollins", "Random House",
              "Bloomsbury", "Simon & Schuster", "Macmillan", "Suhrkamp", "Einaudi",
              "Alfred A. Knopf", "Scribner", "Chatto & Windus", "Hachette", "Kodansha",
              "Shinchosha", "Anagrama", "Feltrinelli", "Hogarth Press", "Allen & Unwin",
              "Heinemann", "Little, Brown and Company", "Jonathan Cape", "Grove Press"]
STUDIOS = sorted(set([f[4] for f in FILMS] + ["Lionsgate", "Pathé", "StudioCanal", "Toho",
                                               "The Walt Disney Company", "Shochiku"]))
AGENCIES = ["Creative Artists Agency", "William Morris Endeavor", "United Talent Agency",
            "Independent Talent Group", "Curtis Brown", "Gersh Agency", "ICM Partners",
            "Artmedia", "Paradigm Talent Agency", "Conway van Gelder Grant", "VMA Talent",
            "Anonymous Content"]
SPORTS = ["association football", "cricket", "ice hockey", "baseball", "basketball",
          "rugby union", "field hockey", "volleyball", "handball", "tennis", "judo", "sumo",
          "taekwondo", "wrestling", "archery", "polo", "badminton", "table tennis", "cycling",
          "skiing"]
CONTINENTS = ["Europe", "Asia", "Africa", "North America", "South America", "Oceania"]
SEAS = sorted(set([r[1] for r in RIVERS] + ["Pacific Ocean", "Indian Ocean", "Aegean Sea",
                                             "Red Sea", "Gulf of Guinea", "Sea of Japan",
                                             "Norwegian Sea", "Persian Gulf"]))
RANGES = sorted(set([m[1] for m in MOUNTAINS] + ["Pyrenees", "Carpathian Mountains",
                                                  "Ural Mountains", "Rocky Mountains",
                                                  "Appalachian Mountains", "Apennines",
                                                  "Hindu Kush", "Pamir Mountains", "Tian Shan",
                                                  "Dinaric Alps", "Drakensberg"]))
STYLES = sorted(set([b[3] for b in BUILDINGS] + ["Gothic Revival", "Baroque", "Art Deco",
                                                  "neoclassicism", "Beaux-Arts",
                                                  "Romanesque architecture"]))
FAMILIES = sorted(set([l[1] for l in LANGUAGES] + ["Dravidian", "Nilo-Saharan", "Mongolic",
                                                    "Tai-Kadai", "Eskimo-Aleut"]))
SCRIPTS = sorted(set([l[2] for l in LANGUAGES] + ["Tamil", "Armenian", "Mongolian", "Tibetan"]))
ASSOCS = sorted(set([u[2] for u in UNIVERSITIES] + ["Universities Australia", "AUN"]))
SCRIPTURES = sorted(set([r[2] for r in RELIGIONS] + ["Bhagavad Gita", "Talmud",
                                                      "Book of Mormon", "Adi Granth"]))
INDUSTRIES = sorted(set([c[2] for c in COMPANIES] + ["shipping", "retail", "steel",
                                                      "chemical", "insurance"]))
EXCHANGES = sorted(set(EXCHANGE_BY_COUNTRY.values()) | set(EXTRA_EXCHANGES))
STADIUMS = [c[2] for c in CLUBS]
LEAGUES = sorted(set(c[3] for c in CLUBS))
AWARDS = {
    "writer": ["Nobel Prize in Literature", "Booker Prize", "Pulitzer Prize for Fiction",
               "Prix Goncourt", "Cervantes Prize", "Franz Kafka Prize",
               "Neustadt International Prize for Literature", "Hans Christian Andersen Award",
               "Jerusalem Prize"],
    "scientist": ["Nobel Prize in Physics", "Nobel Prize in Chemistry", "Copley Medal",
                  "Fields Medal", "Wolf Prize in Physics", "Lasker Award", "Turing Award",
                  "Max Planck Medal", "Royal Medal", "Nobel Prize in Physiology or Medicine"],
    "film": ["Palme d'Or", "Golden Lion", "Golden Bear", "Academy Award for Best Director",
             "Academy Award for Best Actor", "BAFTA Fellowship", "César Award",
             "Silver Bear", "Cecil B. DeMille Award"],
    "musician": ["Grammy Award for Album of the Year", "Polar Music Prize", "Brit Award",
                 "Kennedy Center Honors", "Ivor Novello Award", "Grammy Lifetime Achievement Award",
                 "Echo Music Prize"],
    "football": ["Ballon d'Or", "FIFA World Player of the Year", "European Golden Shoe",
                 "Golden Foot", "Laureus World Sportsman of the Year", "FIFA Coach of the Year",
                 "UEFA Club Football Award"],
    "politician": ["Nobel Peace Prize", "Presidential Medal of Freedom", "Charlemagne Prize",
                   "Sakharov Prize", "Lenin Peace Prize", "Four Freedoms Award",
                   "Jawaharlal Nehru Award"],
    "architect": ["Pritzker Architecture Prize", "RIBA Royal Gold Medal", "AIA Gold Medal",
                  "Praemium Imperiale", "Stirling Prize", "Alvar Aalto Medal"],
    "business": ["Legion of Honour", "Padma Vibhushan", "Order of Merit",
                 "Edison Achievement Award", "Carnegie Medal of Philanthropy",
                 "Order of the Rising Sun"],
}
AWARD_FAMILY = {"writer": "writer", "scientist": "scientist", "director": "film",
                "actor": "film", "musician": "musician", "athlete": "football",
                "coach": "football", "politician": "politician", "architect": "architect",
                "business": "business"}

# ---------------------------------------------------------------------------
# Entity registry
# ---------------------------------------------------------------------------
ENT = defaultdict(list)       # group -> names
INFO = {}                     # name -> dict


def add(group, name, **kw):
    assert name not in INFO, "duplicate entity name: " + name
    ENT[group].append(name)
    INFO[name] = dict(group=group, **kw)


for name, cap, cont, cur, lang in COUNTRIES:
    add("country", name, capital=cap, continent=cont, currency=cur, language=lang)
for name, country, river in CITIES:
    add("city", name, country=country, river=river or None)
for name, mouth, src in RIVERS:
    add("river", name, mouth=mouth, source=src)
for name, rng_, country in MOUNTAINS:
    add("mountain", name, range=rng_, country=country)
for name, fam, script in LANGUAGES:
    add("language", name, family=fam, script=script)
for name, origin, text in RELIGIONS:
    add("religion", name, origin=origin, scripture=text)
for name, city, assoc in UNIVERSITIES:
    add("university", name, city=city, assoc=assoc)
for name, hq, ind in COMPANIES:
    add("company", name, hq=hq, industry=ind)
for name, maker, country in PRODUCTS:
    add("product", name, maker=maker, country=country)
for group, lst in PEOPLE.items():
    for name, country in lst:
        add(group, name, country=country)
for title, author, lang, genre in BOOKS:
    add("book", title, author=author, language=lang, genre=genre)
for title, director, country, lang, studio in FILMS:
    add("film", title, director=director, country=country, language=lang, studio=studio)
for name, city, genre, label in BANDS:
    add("band", name, city=city, genre=genre, label=label)
for title, band in ALBUMS:
    add("album", title, band=band)
for name, city, stadium, league in CLUBS:
    add("club", name, city=city, stadium=stadium, league=league)
for name, inventor, city in INVENTIONS:
    add("invention", name, inventor=inventor, city=city)
for name, architect, city, style in BUILDINGS:
    add("building", name, architect=architect, city=city, style=style)

PERSON_GROUPS = list(PEOPLE.keys())
ALL_PEOPLE = [p for g in PERSON_GROUPS for p in ENT[g]]
CITY_COUNTRY = {c: INFO[c]["country"] for c in ENT["city"]}
CITIES_IN = defaultdict(list)
for c, k in CITY_COUNTRY.items():
    CITIES_IN[k].append(c)
UNIS_IN = defaultdict(list)
for u in ENT["university"]:
    UNIS_IN[CITY_COUNTRY[INFO[u]["city"]]].append(u)


def same_country(group, country):
    return [p for p in ENT[group] if INFO[p]["country"] == country]


def choose(lst, exclude=()):
    c = [x for x in lst if x not in exclude]
    return rng.choice(c)


# ---------------------------------------------------------------------------
# Relations.  pool = list of allowed values (also used for counterfactual updates)
# base(s) returns the initial value.  qs = single-hop question templates.
# ---------------------------------------------------------------------------
RELS = {}


def rel(rid, subjects, pool, template, qs, base, p=1.0):
    RELS[rid] = dict(id=rid, subjects=list(subjects), pool=list(pool), template=template,
                     qs=qs, base=base, p=p)


CITY = ENT["city"]
COUNTRY = ENT["country"]
LANGS = ENT["language"]

rel("citizen", ALL_PEOPLE, COUNTRY, "{s} holds citizenship of {o}.",
    ["Of which country is {s} a national?", "Which country's passport does {s} carry?"],
    lambda s: INFO[s]["country"])
rel("born", ALL_PEOPLE, CITY, "{s} was born in {o}.",
    ["Where was {s} born?", "What is the birthplace of {s}?"],
    lambda s: rng.choice(CITIES_IN.get(INFO[s]["country"]) or CITY))
rel("lives", ALL_PEOPLE, CITY, "{s} lives in {o}.",
    ["In which city does {s} reside?", "Where is {s}'s current home?"],
    lambda s: rng.choice(CITY), p=0.35)
rel("tongue", ALL_PEOPLE, LANGS, "The mother tongue of {s} is {o}.",
    ["What is {s}'s native language?", "Which language did {s} speak first as a child?"],
    lambda s: INFO[INFO[s]["country"]]["language"], p=0.35)
rel("studied", ALL_PEOPLE, ENT["university"], "{s} studied at {o}.",
    ["Which university did {s} attend?", "Where did {s} go to university?"],
    lambda s: rng.choice(UNIS_IN.get(INFO[s]["country"]) or ENT["university"]), p=0.85)
rel("faith", ALL_PEOPLE, ENT["religion"], "{s} is an adherent of {o}.",
    ["What religion does {s} practise?", "Which faith does {s} follow?"],
    lambda s: rng.choice(ENT["religion"]), p=0.25)
for fam, awards in AWARDS.items():
    subj = [p for g in PERSON_GROUPS if AWARD_FAMILY[g] == fam for p in ENT[g]]
    rel("award_" + fam, subj, awards, "{s} was awarded the {o}.",
        ["Which prize did {s} win?", "What honour has {s} received?"],
        (lambda aw: (lambda s: rng.choice(aw)))(awards), p=0.35)

rel("lit_form", ENT["writer"], LIT_FORMS, "{s} is best known for writing {o}.",
    ["What kind of writing is {s} most famous for?"], lambda s: rng.choice(LIT_FORMS))
rel("field", ENT["scientist"], FIELDS, "{s} works in the field of {o}.",
    ["What is {s}'s area of research?", "Which discipline does {s} specialise in?"],
    lambda s: rng.choice(FIELDS))
rel("advisor", ENT["scientist"], ENT["scientist"], "{s}'s doctoral advisor was {o}.",
    ["Who supervised {s}'s doctorate?", "Under whom did {s} complete a PhD?"],
    lambda s: choose(ENT["scientist"], {s}), p=0.7)
rel("employed", ENT["scientist"], ENT["university"], "{s} is employed by {o}.",
    ["Which institution has {s} on its staff?"], lambda s: rng.choice(ENT["university"]))
rel("instrument", ENT["musician"], INSTRUMENTS, "{s} plays the {o}.",
    ["What instrument does {s} play?", "Which instrument is {s} known for?"],
    lambda s: rng.choice(INSTRUMENTS))
rel("signed", ENT["musician"], LABELS, "{s} is signed to {o}.",
    ["Which record label does {s} record for?", "What label has {s} under contract?"],
    lambda s: rng.choice(LABELS))
rel("team", ENT["athlete"], ENT["club"], "{s} plays for {o}.",
    ["Which club does {s} currently represent?", "What team is {s} on?"],
    lambda s: rng.choice(ENT["club"]))
rel("position", ENT["athlete"], POSITIONS, "{s}'s playing position is {o}.",
    ["What position does {s} play?", "In which role on the pitch is {s} deployed?"],
    lambda s: rng.choice(POSITIONS))
rel("party", ENT["politician"], PARTIES, "{s} is a member of the {o}.",
    ["Which political party does {s} belong to?"], lambda s: rng.choice(PARTIES))
rel("office", ENT["politician"], OFFICES, "{s} holds the office of {o}.",
    ["What government post does {s} hold?"], lambda s: rng.choice(OFFICES), p=0.7)
rel("works_for", ENT["business"], ENT["company"], "{s} works for {o}.",
    ["Which company employs {s}?", "Who is {s}'s employer?"],
    lambda s: rng.choice(ENT["company"]))
rel("debut", ENT["actor"], ENT["film"], "{s} made a screen debut in {o}.",
    ["In what film did {s} first appear on screen?"], lambda s: rng.choice(ENT["film"]))
rel("agency", ENT["actor"] + ENT["director"], AGENCIES, "{s} is represented by {o}.",
    ["Which talent agency represents {s}?"], lambda s: rng.choice(AGENCIES), p=0.6)
rel("mentor", ENT["architect"], ENT["architect"], "{s} trained under {o}.",
    ["Who was {s}'s architectural mentor?"], lambda s: choose(ENT["architect"], {s}))
rel("coach_start", ENT["coach"], ENT["club"], "{s} began a coaching career at {o}.",
    ["At which club did {s} first work as a coach?"], lambda s: rng.choice(ENT["club"]))

BIZ = ENT["business"]
rel("hq", ENT["company"], CITY, "{s} is headquartered in {o}.",
    ["Where is {s}'s head office?", "In which city does {s} keep its headquarters?"],
    lambda s: INFO[s]["hq"])
rel("founded_city", ENT["company"], CITY, "{s} was founded in {o}.",
    ["In which city was {s} established?"],
    lambda s: rng.choice(CITIES_IN[CITY_COUNTRY[INFO[s]["hq"]]]), p=0.8)
rel("founder", ENT["company"], BIZ, "{o} founded {s}.",
    ["Who started {s}?", "Who is the founder of {s}?"],
    lambda s: rng.choice(same_country("business", CITY_COUNTRY[INFO[s]["hq"]]) or BIZ))
rel("ceo", ENT["company"], BIZ, "The chief executive officer of {s} is {o}.",
    ["Who runs {s}?", "Who is the CEO of {s}?"],
    lambda s: rng.choice(same_country("business", CITY_COUNTRY[INFO[s]["hq"]]) or BIZ))
rel("parent", ENT["company"], ENT["company"], "{s} is a subsidiary of {o}.",
    ["Which company owns {s}?", "What is the parent company of {s}?"],
    lambda s: choose(ENT["company"], {s}), p=0.4)
rel("industry", ENT["company"], INDUSTRIES, "{s} operates in the {o} industry.",
    ["What sector is {s} in?", "In which line of business is {s}?"],
    lambda s: INFO[s]["industry"])
rel("exchange", ENT["company"], EXCHANGES, "Shares of {s} are traded on the {o}.",
    ["On which stock exchange is {s} listed?"],
    lambda s: EXCHANGE_BY_COUNTRY.get(CITY_COUNTRY[INFO[s]["hq"]], "Nasdaq"))

rel("maker", ENT["product"], ENT["company"], "{s} is made by {o}.",
    ["Which company manufactures {s}?", "Who is the maker of {s}?"],
    lambda s: INFO[s]["maker"])
rel("assembled", ENT["product"], COUNTRY, "{s} is assembled in {o}.",
    ["In which country is {s} put together?"], lambda s: INFO[s]["country"])

POL = ENT["politician"]
rel("capital", COUNTRY, CITY, "The capital of {s} is {o}.",
    ["What is {s}'s capital city?", "Which city is {s}'s capital?"],
    lambda s: INFO[s]["capital"])
rel("language", COUNTRY, LANGS, "The official language of {s} is {o}.",
    ["What language is official in {s}?", "Which language has official status in {s}?"],
    lambda s: INFO[s]["language"])
rel("currency", COUNTRY, sorted(set(c[3] for c in COUNTRIES)), "{s} uses the {o} as its currency.",
    ["What is the currency of {s}?", "What money circulates in {s}?"],
    lambda s: INFO[s]["currency"])
rel("hos", COUNTRY, POL, "{o} is the head of state of {s}.",
    ["Who is {s}'s head of state?", "Who serves as head of state in {s}?"],
    lambda s: rng.choice(same_country("politician", s) or POL))
rel("hog", COUNTRY, POL, "The head of government of {s} is {o}.",
    ["Who leads the government of {s}?", "Who is {s}'s head of government?"],
    lambda s: rng.choice(same_country("politician", s) or POL), p=0.8)
rel("continent", COUNTRY, CONTINENTS, "{s} is located in {o}.",
    ["On which continent is {s}?"], lambda s: INFO[s]["continent"])
rel("sport", COUNTRY, SPORTS, "The national sport of {s} is {o}.",
    ["What is {s}'s national sport?"], lambda s: rng.choice(SPORTS))

CITY_RIVERS = sorted(set(INFO[c]["river"] for c in CITY if INFO[c]["river"]))
rel("city_country", CITY, COUNTRY, "{s} is a city in {o}.",
    ["Which country is {s} in?", "In what country can {s} be found?"],
    lambda s: INFO[s]["country"])
rel("mayor", CITY, POL, "{o} is the mayor of {s}.",
    ["Who is {s}'s mayor?", "Who governs {s} as mayor?"],
    lambda s: rng.choice(same_country("politician", INFO[s]["country"]) or POL))
rel("twin", CITY, CITY, "{s} is twinned with {o}.",
    ["What is {s}'s twin town?", "Which city is paired with {s} as a sister city?"],
    lambda s: choose(CITY, {s}), p=0.4)
rel("river", [c for c in CITY if INFO[c]["river"]], CITY_RIVERS, "{s} lies on the banks of the {o}.",
    ["Which river runs through {s}?"], lambda s: INFO[s]["river"])

WRI = ENT["writer"]
rel("author", ENT["book"], WRI, "{o} wrote {s}.",
    ["Who is the author of {s}?", "Who penned {s}?"], lambda s: INFO[s]["author"])
rel("book_lang", ENT["book"], LANGS, "{s} was originally written in {o}.",
    ["What was the original language of {s}?", "In which language was {s} first composed?"],
    lambda s: INFO[s]["language"])
rel("publisher", ENT["book"], PUBLISHERS, "{s} was first published by {o}.",
    ["Which publishing house first released {s}?", "Who was the original publisher of {s}?"],
    lambda s: rng.choice(PUBLISHERS))
rel("book_genre", ENT["book"], BOOK_GENRES, "{s} is a work of {o}.",
    ["What genre does {s} belong to?"], lambda s: INFO[s]["genre"])

rel("director", ENT["film"], ENT["director"], "{s} was directed by {o}.",
    ["Who directed {s}?", "Who is the director of {s}?"], lambda s: INFO[s]["director"])
rel("composer", ENT["film"], ENT["musician"], "The score of {s} was composed by {o}.",
    ["Who wrote the music for {s}?", "Who is the composer of the soundtrack of {s}?"],
    lambda s: rng.choice(ENT["musician"]))
rel("film_country", ENT["film"], COUNTRY, "{s} originates from {o}.",
    ["Which country produced the film {s}?", "What is the country of origin of {s}?"],
    lambda s: INFO[s]["country"])
rel("lead", ENT["film"], ENT["actor"], "{o} plays the lead role in {s}.",
    ["Who stars in {s}?", "Who is the lead actor of {s}?"],
    lambda s: rng.choice(same_country("actor", INFO[s]["country"]) or ENT["actor"]))
rel("film_lang", ENT["film"], LANGS, "The original language of {s} is {o}.",
    ["In which language was {s} filmed?", "What language is {s} in?"],
    lambda s: INFO[s]["language"])
rel("studio", ENT["film"], STUDIOS, "{s} was produced by {o}.",
    ["Which studio made {s}?", "What studio is behind {s}?"], lambda s: INFO[s]["studio"])

rel("performer", ENT["album"], ENT["band"], "{s} is an album by {o}.",
    ["Which band recorded {s}?", "Who released the album {s}?"], lambda s: INFO[s]["band"])
rel("album_label", ENT["album"], LABELS, "{s} was released under the {o} label.",
    ["On what record label did {s} come out?"],
    lambda s: INFO[INFO[s]["band"]]["label"])
rel("album_producer", ENT["album"], PRODUCERS, "{s} was produced by {o}.",
    ["Who was the producer of {s}?", "Who produced {s}?"], lambda s: rng.choice(PRODUCERS))

rel("origin", ENT["band"], CITY, "{s} was formed in {o}.",
    ["What city is {s} originally from?", "In which city did {s} get together?"],
    lambda s: INFO[s]["city"])
rel("band_genre", ENT["band"], sorted(set(b[2] for b in BANDS)), "{s} is a {o} band.",
    ["What style of music does {s} play?", "What genre is {s}?"], lambda s: INFO[s]["genre"])
rel("vocalist", ENT["band"], ENT["musician"], "The lead vocalist of {s} is {o}.",
    ["Who sings lead for {s}?", "Who fronts {s} as lead singer?"],
    lambda s: rng.choice(ENT["musician"]))
rel("band_label", ENT["band"], LABELS, "{s} records for {o}.",
    ["Which record company is {s} signed with?"], lambda s: INFO[s]["label"])

rel("club_city", ENT["club"], CITY, "{s} is based in {o}.",
    ["What city does {s} play out of?", "In which city is {s}'s home?"],
    lambda s: INFO[s]["city"])
rel("stadium", ENT["club"], STADIUMS, "{s} plays its home games at {o}.",
    ["What is the home ground of {s}?", "At which stadium does {s} host matches?"],
    lambda s: INFO[s]["stadium"])
rel("manager", ENT["club"], ENT["coach"], "{s} is managed by {o}.",
    ["Who is the manager of {s}?", "Who coaches {s}?"], lambda s: rng.choice(ENT["coach"]))
rel("league", ENT["club"], LEAGUES, "{s} competes in the {o}.",
    ["In which league does {s} play?"], lambda s: INFO[s]["league"])
rel("club_owner", ENT["club"], BIZ, "{s} is owned by {o}.",
    ["Who owns {s}?"], lambda s: rng.choice(BIZ), p=0.5)

rel("univ_loc", ENT["university"], CITY, "{s} is located in {o}.",
    ["In which city is {s}?", "Where is the campus of {s}?"], lambda s: INFO[s]["city"])
rel("president", ENT["university"], ENT["scientist"], "The president of {s} is {o}.",
    ["Who heads {s}?", "Who leads {s} as its president?"],
    lambda s: rng.choice(ENT["scientist"]))
rel("assoc", ENT["university"], ASSOCS, "{s} is a member of the {o}.",
    ["Which university association does {s} belong to?"], lambda s: INFO[s]["assoc"])

rel("rel_origin", ENT["religion"], COUNTRY, "{s} originated in {o}.",
    ["Where did {s} begin?"], lambda s: INFO[s]["origin"])
rel("scripture", ENT["religion"], SCRIPTURES, "The principal scripture of {s} is the {o}.",
    ["What is the holy book of {s}?"], lambda s: INFO[s]["scripture"])
rel("family", LANGS, FAMILIES, "{s} belongs to the {o} language family.",
    ["What family of languages is {s} part of?"], lambda s: INFO[s]["family"])
rel("script", LANGS, SCRIPTS, "{s} is written using the {o} script.",
    ["What writing system is used for {s}?"], lambda s: INFO[s]["script"])

rel("inventor", ENT["invention"], ENT["scientist"], "{s} was invented by {o}.",
    ["Who invented {s}?", "Who is credited as the inventor of {s}?"],
    lambda s: INFO[s]["inventor"])
rel("demo", ENT["invention"], CITY, "{s} was first demonstrated in {o}.",
    ["In which city was {s} first shown publicly?"], lambda s: INFO[s]["city"])

rel("architect", ENT["building"], ENT["architect"], "{s} was designed by {o}.",
    ["Who was the architect of {s}?", "Who designed {s}?"], lambda s: INFO[s]["architect"])
rel("building_city", ENT["building"], CITY, "{s} stands in {o}.",
    ["In which city is {s} located?"], lambda s: INFO[s]["city"])
rel("style", ENT["building"], STYLES, "The architectural style of {s} is {o}.",
    ["In what style is {s} built?"], lambda s: INFO[s]["style"])

rel("mouth", ENT["river"], SEAS, "{s} flows into the {o}.",
    ["Where does {s} empty?", "Into which body of water does {s} drain?"],
    lambda s: INFO[s]["mouth"])
rel("source", ENT["river"], COUNTRY, "{s} rises in {o}.",
    ["In which country is the source of {s}?"], lambda s: INFO[s]["source"])
rel("range", ENT["mountain"], RANGES, "{s} is part of the {o}.",
    ["Which mountain range contains {s}?"], lambda s: INFO[s]["range"])
rel("mountain_country", ENT["mountain"], COUNTRY, "{s} is situated in {o}.",
    ["In which country does {s} rise?"], lambda s: INFO[s]["country"])

# ---------------------------------------------------------------------------
# Multi-hop chain types: (r1, r2, question templates)
# ---------------------------------------------------------------------------
CHAINS = [
    ("born", "city_country", ["Which country is home to the city where {s} was born?"]),
    ("lives", "mayor", ["Who is the mayor of the city that {s} lives in?"]),
    ("studied", "univ_loc", ["In what city is the university that {s} attended?"]),
    ("studied", "president", ["Who heads the university where {s} studied?"]),
    ("hq", "city_country", ["Which country hosts the head office of {s}?"]),
    ("ceo", "citizen", ["Of which country is the chief executive of {s} a citizen?"]),
    ("founder", "born", ["Where was the person who founded {s} born?"]),
    ("parent", "hq", ["In which city is the parent company of {s} headquartered?"]),
    ("maker", "ceo", ["Who is the chief executive of the company that makes {s}?"]),
    ("maker", "hq", ["In which city does the maker of {s} have its headquarters?"]),
    ("capital", "mayor", ["Who is the mayor of the capital of {s}?"]),
    ("hos", "born", ["In which city was the head of state of {s} born?"]),
    ("city_country", "capital", ["What is the capital of the country that {s} belongs to?"]),
    ("city_country", "currency", ["Which currency is used in the country where {s} lies?"]),
    ("author", "citizen", ["Which country is the author of {s} a citizen of?"]),
    ("author", "born", ["Where was the writer of {s} born?"]),
    ("author", "studied", ["Which university did the author of {s} attend?"]),
    ("director", "born", ["In which city was the director of {s} born?"]),
    ("director", "studied", ["Where did the director of {s} go to university?"]),
    ("lead", "citizen", ["What country is the lead actor of {s} a citizen of?"]),
    ("composer", "instrument", ["What instrument does the composer of the score of {s} play?"]),
    ("performer", "origin", ["In which city was the band behind the album {s} formed?"]),
    ("vocalist", "born", ["Where was the lead singer of {s} born?"]),
    ("club_city", "city_country", ["In which country is the home city of {s}?"]),
    ("manager", "citizen", ["Which country is the manager of {s} a citizen of?"]),
    ("team", "manager", ["Who manages the club that {s} plays for?"]),
    ("team", "club_city", ["In which city is the club {s} plays for based?"]),
    ("team", "league", ["Which league does {s}'s club compete in?"]),
    ("advisor", "studied", ["Which university did {s}'s doctoral supervisor attend?"]),
    ("univ_loc", "city_country", ["In which country is the city where {s} is located?"]),
    ("architect", "citizen", ["Of which country is the architect of {s} a citizen?"]),
    ("building_city", "city_country", ["In which country is the city where {s} stands?"]),
    ("inventor", "born", ["Where was the inventor of {s} born?"]),
    ("mountain_country", "capital", ["What is the capital of the country in which {s} is situated?"]),
    ("source", "continent", ["On which continent is the country where {s} rises?"]),
    ("citizen", "hos", ["Who is the head of state of the country {s} is a citizen of?"]),
    ("citizen", "capital", ["What is the capital of the country whose citizenship {s} holds?"]),
    ("hq", "mayor", ["Who is the mayor of the city where {s} is headquartered?"]),
    ("works_for", "hq", ["In which city is the employer of {s} headquartered?"]),
    ("employed", "univ_loc", ["In which city is the institution that employs {s}?"]),
]

ALIASES = {
    "United States": ["United States", "USA", "US", "United States of America"],
    "United Kingdom": ["United Kingdom", "UK", "Britain"],
    "New York City": ["New York City", "New York"],
    "Washington, D.C.": ["Washington, D.C.", "Washington"],
    "Massachusetts Institute of Technology": ["Massachusetts Institute of Technology", "MIT"],
    "University of California, Los Angeles": ["University of California, Los Angeles", "UCLA"],
    "Mandarin Chinese": ["Mandarin Chinese", "Mandarin"],
    "United States dollar": ["United States dollar", "US dollar"],
    "New York Stock Exchange": ["New York Stock Exchange", "NYSE"],
    "Paris Saint-Germain": ["Paris Saint-Germain", "PSG"],
    "Association of American Universities": ["Association of American Universities", "AAU"],
    "Indian Institute of Technology Bombay": ["Indian Institute of Technology Bombay", "IIT Bombay"],
    "Metro-Goldwyn-Mayer": ["Metro-Goldwyn-Mayer", "MGM"],
    "League of European Research Universities": ["League of European Research Universities", "LERU"],
    "Ludwig Maximilian University of Munich": ["Ludwig Maximilian University of Munich", "LMU Munich"],
    "National Autonomous University of Mexico": ["National Autonomous University of Mexico", "UNAM"],
    "Liverpool F.C.": ["Liverpool F.C.", "Liverpool FC"],
}


def answers_for(v):
    return list(ALIASES.get(v, [v]))


# ---------------------------------------------------------------------------
# 1) Base facts
# ---------------------------------------------------------------------------
hist = {}          # (s, rid) -> list of values in serial order
base_order = []    # list of (s, rid)
for rid, R in RELS.items():
    for s in R["subjects"]:
        if R["p"] < 1.0 and rng.random() >= R["p"]:
            continue
        v = R["base"](s)
        assert v is not None and v in R["pool"], (rid, s, v)
        hist[(s, rid)] = [v]
        base_order.append((s, rid))

used = set()       # pairs read by some question (never touched by another question)
updated = {}       # pair -> number of updates


def new_value(pair, exclude=(), ok=None):
    s, rid = pair
    R = RELS[rid]
    bad = set(hist[pair]) | set(exclude) | {s}
    cands = [v for v in R["pool"] if v not in bad and (ok is None or ok(v))]
    if rid == "capital":
        same = [v for v in cands if CITY_COUNTRY.get(v) == s]
        if same:
            cands = same
    elif rid == "city_country":
        same = [v for v in cands if INFO[v]["continent"] == INFO[INFO[s]["country"]]["continent"]]
        if same:
            cands = same
    return rng.choice(cands) if cands else None


def cur(pair):
    return hist[pair][-1]


# ---------------------------------------------------------------------------
# 2) Multi-hop chains
# ---------------------------------------------------------------------------
multi_specs = []
modes = (["h1"] * 20 + ["h2"] * 20 + ["both"] * 10)
rng.shuffle(modes)
twice_slots = set(rng.sample(range(N_MULTI), N_MULTI_TWICE))
chain_cycle = list(range(len(CHAINS)))
rng.shuffle(chain_cycle)
ci = 0
qi = 0
attempts = 0
while qi < N_MULTI:
    attempts += 1
    assert attempts < 20000, "could not build multi-hop chains"
    r1, r2, qts = CHAINS[chain_cycle[ci % len(chain_cycle)]]
    mode = modes[qi]
    twice = qi in twice_slots
    subs = [s for s in RELS[r1]["subjects"] if (s, r1) in hist and (s, r1) not in used]
    if not subs:
        ci += 1
        continue
    s = rng.choice(subs)
    p1 = (s, r1)
    e0 = cur(p1)
    p2_old = (e0, r2)
    if p2_old not in hist or p2_old in used:
        ci += 1 if attempts % 7 == 0 else 0
        continue
    plan_updates = []   # list of (pair, [new values])
    reads = {p1, p2_old}
    if mode in ("h1", "both"):
        k = 2 if (twice and mode == "h1") else 1
        inter = [e0]
        ok_all = True
        for _ in range(k):
            def ok(v, inter=inter):
                pv = (v, r2)
                if pv not in hist or pv in used or pv in reads:
                    return False
                return all(cur(pv) != cur((e, r2)) for e in inter)
            v = new_value(p1, exclude=inter, ok=ok)
            if v is None:
                ok_all = False
                break
            inter.append(v)
            reads.add((v, r2))
        if not ok_all:
            continue
        plan_updates.append((p1, inter[1:]))
        e_final = inter[-1]
        if mode == "both":
            pf = (e_final, r2)
            k2 = 2 if twice else 1
            olds = {cur((e, r2)) for e in inter}
            vals = []
            for _ in range(k2):
                v = new_value(pf, exclude=olds | set(vals))
                if v is None:
                    break
                vals.append(v)
            if len(vals) != k2:
                continue
            plan_updates.append((pf, vals))
    else:  # h2
        k2 = 2 if twice else 1
        vals = []
        for _ in range(k2):
            v = new_value(p2_old, exclude=set(vals))
            if v is None:
                break
            vals.append(v)
        if len(vals) != k2:
            continue
        plan_updates.append((p2_old, vals))
    # commit
    for pair, vals in plan_updates:
        hist[pair].extend(vals)
        updated[pair] = len(vals)
    used |= reads
    multi_specs.append(dict(s=s, r1=r1, r2=r2, q=rng.choice(qts).format(s=s), mode=mode))
    qi += 1
    ci += 1

# ---------------------------------------------------------------------------
# 3) Single-hop questions
# ---------------------------------------------------------------------------
single_specs = []
rel_ids = [r for r in RELS if r not in ("river",) or True]
rng.shuffle(rel_ids)
twice_single = set(rng.sample(range(N_SINGLE), N_SINGLE_TWICE))
ri = 0
attempts = 0
while len(single_specs) < N_SINGLE:
    attempts += 1
    assert attempts < 20000
    rid = rel_ids[ri % len(rel_ids)]
    ri += 1
    cands = [p for p in base_order if p[1] == rid and p not in used]
    if not cands:
        continue
    pair = rng.choice(cands)
    k = 2 if len(single_specs) in twice_single else 1
    vals = []
    for _ in range(k):
        v = new_value(pair, exclude=set(vals))
        if v is None:
            break
        vals.append(v)
    if len(vals) != k:
        continue
    hist[pair].extend(vals)
    updated[pair] = k
    used.add(pair)
    q = rng.choice(RELS[rid]["qs"]).format(s=pair[0])
    single_specs.append(dict(pair=pair, q=q))

# ---------------------------------------------------------------------------
# 4) Ordering: base facts shuffled, updates placed later (near or far)
# ---------------------------------------------------------------------------
rng.shuffle(base_order)
N = len(base_order)
upd_pairs = set(updated)
limit = int(0.72 * N)
early_free = [i for i in range(int(0.6 * N)) if base_order[i] not in upd_pairs]
rng.shuffle(early_free)
for i in range(N):
    if base_order[i] in upd_pairs and i > limit:
        j = early_free.pop()
        base_order[i], base_order[j] = base_order[j], base_order[i]
records = []   # (key, s, rid, value)
pos = {p: i for i, p in enumerate(base_order)}
for p in base_order:
    records.append((float(pos[p]), p[0], p[1], hist[p][0]))
for p, k in updated.items():
    last = float(pos[p])
    for j in range(k):
        if rng.random() < 0.45:
            key = last + rng.uniform(15, 400)
        else:
            key = rng.uniform(last + 15, max(last + 30, N + 0.5))
        key = min(key, N + 0.9 - 0.01 * (k - j))
        assert key > last
        records.append((key, p[0], p[1], hist[p][1 + j]))
        last = key
records.sort(key=lambda r: r[0])


def render(rid, s, v):
    t = RELS[rid]["template"].format(s=s, o=v)
    return t[0].upper() + t[1:]


facts = []
serial_records = []
for i, (_, s, rid, v) in enumerate(records):
    facts.append("%d. %s" % (i, render(rid, s, v)))
    serial_records.append((s, rid, v))

# ---------------------------------------------------------------------------
# 5) Questions with gold / outdated, recomputed from the serial-ordered list
# ---------------------------------------------------------------------------
by_pair = defaultdict(list)    # pair -> [(serial, value)]
for i, (s, rid, v) in enumerate(serial_records):
    by_pair[(s, rid)].append((i, v))


def newest(pair):
    return max(by_pair[pair])[1]


def all_vals(pair):
    out = []
    for _, v in sorted(by_pair[pair]):
        if v not in out:
            out.append(v)
    return out


single_hop = []
for sp in single_specs:
    gold = newest(sp["pair"])
    outdated = [v for v in all_vals(sp["pair"]) if v != gold]
    single_hop.append({"q": sp["q"], "answers": answers_for(gold), "outdated": outdated})

multi_hop = []
for sp in multi_specs:
    p1 = (sp["s"], sp["r1"])
    gold = newest((newest(p1), sp["r2"]))
    cands = []
    for e in all_vals(p1):
        for v in all_vals((e, sp["r2"])):
            if v not in cands:
                cands.append(v)
    outdated = [v for v in cands if v != gold]
    multi_hop.append({"q": sp["q"], "answers": answers_for(gold), "outdated": outdated})

# ---------------------------------------------------------------------------
# 6) Validation
# ---------------------------------------------------------------------------
def validate():
    # serials consecutive from 0
    for i, f in enumerate(facts):
        m = re.match(r"^(\d+)\. (.+)$", f)
        assert m and int(m.group(1)) == i, f
    # every line parses back to exactly one (relation, subject, value)
    regs = []
    for rid, R in RELS.items():
        parts = re.split(r"(\{s\}|\{o\})", R["template"])
        pat = "".join("(?P<s>.+?)" if x == "{s}" else "(?P<o>.+?)" if x == "{o}" else re.escape(x)
                      for x in parts)
        regs.append((rid, re.compile("^" + pat + "$"), set(R["subjects"]),
                     set(R["pool"])))
    parsed = {}
    for i, f in enumerate(facts):
        text = f.split(". ", 1)[1]
        hits = []
        for rid, rx, subj, pool in regs:
            for t in {text, text[0].lower() + text[1:]}:
                m = rx.match(t)
                if m and m.group("s") in subj and m.group("o") in pool:
                    hits.append((m.group("s"), rid, m.group("o")))
        hits = list(set(hits))
        assert len(hits) == 1, (f, hits)
        assert hits[0] == serial_records[i], (f, hits, serial_records[i])
        parsed.setdefault((hits[0][0], hits[0][1]), []).append((i, hits[0][2]))
    newest_p = {k: max(v)[1] for k, v in parsed.items()}
    # single hop
    assert len(single_hop) == N_SINGLE
    for sp, q in zip(single_specs, single_hop):
        assert q["answers"][0] == newest_p[sp["pair"]]
        assert len(parsed[sp["pair"]]) >= 2
        assert q["outdated"]
        # question must not copy the fact wording
        for seg in re.split(r"\{s\}|\{o\}", RELS[sp["pair"][1]]["template"]):
            seg = seg.strip(" .").lower()
            if len(seg) >= 8:
                assert seg not in q["q"].lower(), (q["q"], seg)
    # multi hop
    assert len(multi_hop) == N_MULTI
    for sp, q in zip(multi_specs, multi_hop):
        p1 = (sp["s"], sp["r1"])
        assert p1 in parsed
        mid = newest_p[p1]
        assert (mid, sp["r2"]) in parsed
        assert q["answers"][0] == newest_p[(mid, sp["r2"])]
        assert len(parsed[p1]) >= 2 or len(parsed[(mid, sp["r2"])]) >= 2
        for e in {v for _, v in parsed[p1]}:
            assert (e, sp["r2"]) in parsed, "missing hop fact"
        assert q["outdated"]
    # gold never among outdated (incl. aliases)
    for q in single_hop + multi_hop:
        gold = {a.lower() for a in q["answers"]}
        for o in q["outdated"]:
            assert not ({a.lower() for a in answers_for(o)} & gold), q
    # update counts
    multi_upd = sum(1 for k, v in parsed.items() if len(v) >= 2)
    twice = sum(1 for k, v in parsed.items() if len(v) == 3)
    assert all(len(v) <= 3 for v in parsed.values())
    assert multi_upd == len(updated) and twice == sum(1 for v in updated.values() if v == 2)
    # updated values distinct from earlier values
    for k, v in parsed.items():
        vals = [x for _, x in sorted(v)]
        assert len(set(vals)) == len(vals), (k, vals)
    # no duplicate questions
    qs = [q["q"] for q in single_hop + multi_hop]
    assert len(qs) == len(set(qs))
    return multi_upd, twice


n_updated, n_twice = validate()

out = {"facts": facts, "single_hop": single_hop, "multi_hop": multi_hop}
with open(os.path.join(OUT_DIR, "set3.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, ensure_ascii=False, indent=1)

rel_counts = Counter(rid for _, rid, _ in serial_records)
templates = {RELS[r]["template"] for r in rel_counts}
mode_counts = Counter(sp["mode"] for sp in multi_specs)
gaps = []
for k, v in by_pair.items():
    if len(v) >= 2:
        s = sorted(v)
        gaps.extend(s[j + 1][0] - s[j][0] for j in range(len(s) - 1))
gaps.sort()
stats = dict(
    facts=len(facts), base_facts=N, update_facts=len(facts) - N,
    relation_ids=len(rel_counts), distinct_templates=len(templates),
    entities=len(INFO), updated_pairs=n_updated, updated_twice=n_twice,
    single_hop=len(single_hop), multi_hop=len(multi_hop),
    multi_modes=dict(mode_counts), chain_types=len({(s["r1"], s["r2"]) for s in multi_specs}),
    gap_min=gaps[0], gap_median=gaps[len(gaps) // 2], gap_max=gaps[-1],
)

readme = """# Fresh "facts that change" set 3

Files: `generate3.py` (generator), `set3.json` (output), this README.

Written independently of the system under test and of the earlier fresh sets
(no code, data or results from the repository were read, and the public
MemoryAgentBench data was not downloaded). Only the *format* follows the
public FactConsolidation task: a numbered list of short encyclopedic facts;
when two facts give different values for the same subject and relation, the
one with the larger serial number wins.

## How it was made

* `python3 generate3.py` (standard library only), random seed `{seed}`.
  Re-running reproduces `set3.json` exactly.
* Entities are hand-written lists of real people (writers, directors, actors,
  musicians, footballers, coaches, scientists, architects, politicians,
  business people), companies, products, countries, cities, books, films,
  albums, bands, football clubs, universities, religions, languages,
  inventions, buildings, rivers and mountains ({entities} entities).
  Similar names are included on purpose (e.g. two Manchester clubs, Inter
  Milan / Inter Miami, Thomas / Gerd / Heinrich Mann-style pairs, several
  "Santiago"s, Alien / Aliens, Columbia University / Columbia Pictures /
  Columbia Records, Mount Elbrus / Mount Elbert).
* {relation_ids} relation ids ({distinct_templates} distinct sentence templates;
  the eight per-profession "award" relations share one template). Templates
  use mixed forms: active ("X wrote Y"), passive ("Y was directed by X"),
  possessive, "the X of Y is Z", value-first ("Z is the mayor of Y"), and
  deliberately similar phrasings for different relations ("plays for" /
  "plays the" / "plays its home games at"; "was founded in" / "was formed in" /
  "founded"; "is located in" / "is situated in" / "stands in" / "is based in" /
  "lives in"; "is a member of the" for both parties and university networks;
  "was produced by" for both films and albums).
* Base values: real-world values where the lists carry them (capitals,
  currencies, city countries, book authors, film directors, band origins,
  clubs' cities and stadiums, ...); otherwise sampled from a plausible pool
  for the relation (birthplace = a city in the person's country, CEO = a
  business person, etc.). Some relations are kept only for part of the
  subjects so subjects differ in which facts they have.
* Updates: {updated_pairs} subject+relation pairs get a later counterfactual value
  from the same relation pool (always different from every earlier value;
  capitals move to another city of the same country, cities move to another
  country of the same continent). {updated_twice} of them are updated twice (three
  values, last wins). Every update uses the same template as its original.
  Originals sit in the first ~72% of the list; each update is placed either
  shortly after (15-400 lines) or anywhere later. Gap between consecutive
  values of a pair: min {gap_min}, median {gap_median}, max {gap_max} lines.
* Facts: {facts} total = {base_facts} base + {update_facts} update lines.

## Questions

* `single_hop`: {single_hop} questions, one per updated pair (100 distinct pairs,
  20 of them updated twice), worded differently from the fact template
  (checked automatically: no template phrase of 8+ characters appears in the
  question). Gold = value of the highest-serial fact for that pair.
* `multi_hop`: {multi_hop} two-hop questions over {chain_types} chain types (e.g.
  film -> director -> birthplace, company -> CEO -> citizenship, city ->
  country -> capital). Update placement: {multi_modes} (h1 = first hop
  updated, h2 = second hop updated for the current intermediate, both = both).
  10 of the updated hops are updated twice. Gold follows the newest value at
  every hop; every hop fact exists, including the second-hop fact of every
  outdated intermediate.
* Each question has `answers` (gold first, plus an obvious alias when one
  exists, e.g. UK, NYSE, MIT) and `outdated` (all superseded values; for
  multi-hop, every answer reachable by using an outdated value at any hop).
* A pair read by one question is never touched by another question, so
  questions do not interfere with each other.

## Validation (inside generate3.py)

Serials consecutive from 0; every line parses back to exactly one
(relation, subject, value); single-hop gold equals the newest value of the
pair; multi-hop chains resolve with newest values and all hop facts exist;
gold never appears among outdated values (aliases included); counts of
updated / twice-updated pairs match; no value repeats within a pair's
history; no duplicate questions.
""".format(seed=SEED, **stats)
with open(os.path.join(OUT_DIR, "README3.md"), "w", encoding="utf-8") as fh:
    fh.write(readme)

print(json.dumps(stats, indent=1))
print("validation passed")
