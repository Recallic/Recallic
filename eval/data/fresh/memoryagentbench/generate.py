#!/usr/bin/env python3
"""Fresh "facts that change" dataset, modelled on the MemoryAgentBench
FactConsolidation task.

A long numbered list of short encyclopedic facts about real-world entities.
Some subject+relation pairs are later restated with a counterfactual value
(larger serial number wins). Questions ask for the newest value.

All entities, relation templates and question templates below are written
by hand for this file. Standard library only. Fixed seed.

    python3 generate.py          # writes set1.json next to this file and validates it
"""
import json
import os
import random
import sys

SEED = 20261204
TARGET_UPDATED_PAIRS = 160
TARGET_TWICE = 30
N_SINGLE = 100
N_MULTI = 50
N_CHAIN_CANDIDATES = 75

HERE = os.path.dirname(os.path.abspath(__file__))


def rows(block, n):
    out = []
    for line in block.strip().splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        parts = [p.strip() for p in line.split('|')]
        parts += [''] * (n - len(parts))
        assert len(parts) == n, line
        out.append(parts)
    return out


# ---------------------------------------------------------------------------
# Hand-written entity tables
# ---------------------------------------------------------------------------

# name | capital | official language | currency | continent
COUNTRIES = rows("""
United States|Washington, D.C.|English|US dollar|North America
Canada|Ottawa|English|Canadian dollar|North America
Mexico|Mexico City|Spanish|Mexican peso|North America
Cuba|Havana|Spanish|Cuban peso|North America
Jamaica|Kingston|English|Jamaican dollar|North America
Barbados|Bridgetown|English|Barbadian dollar|North America
Costa Rica|San José|Spanish|Costa Rican colón|North America
Panama|Panama City|Spanish|balboa|North America
Guatemala|Guatemala City|Spanish|quetzal|North America
Honduras|Tegucigalpa|Spanish|lempira|North America
Dominican Republic|Santo Domingo|Spanish|Dominican peso|North America
Haiti|Port-au-Prince|French|gourde|North America
Brazil|Brasília|Portuguese|Brazilian real|South America
Argentina|Buenos Aires|Spanish|Argentine peso|South America
Chile|Santiago|Spanish|Chilean peso|South America
Peru|Lima|Spanish|Peruvian sol|South America
Colombia|Bogotá|Spanish|Colombian peso|South America
Venezuela|Caracas|Spanish|bolívar|South America
Uruguay|Montevideo|Spanish|Uruguayan peso|South America
Paraguay|Asunción|Spanish|guaraní|South America
Bolivia|Sucre|Spanish|boliviano|South America
Ecuador|Quito|Spanish|US dollar|South America
United Kingdom|London|English|pound sterling|Europe
Ireland|Dublin|Irish|euro|Europe
France|Paris|French|euro|Europe
Germany|Berlin|German|euro|Europe
Italy|Rome|Italian|euro|Europe
Spain|Madrid|Spanish|euro|Europe
Portugal|Lisbon|Portuguese|euro|Europe
Netherlands|Amsterdam|Dutch|euro|Europe
Belgium|Brussels|Dutch|euro|Europe
Switzerland|Bern|German|Swiss franc|Europe
Austria|Vienna|German|euro|Europe
Sweden|Stockholm|Swedish|Swedish krona|Europe
Norway|Oslo|Norwegian|Norwegian krone|Europe
Denmark|Copenhagen|Danish|Danish krone|Europe
Finland|Helsinki|Finnish|euro|Europe
Iceland|Reykjavík|Icelandic|Icelandic króna|Europe
Poland|Warsaw|Polish|złoty|Europe
Czech Republic|Prague|Czech|Czech koruna|Europe
Slovakia|Bratislava|Slovak|euro|Europe
Hungary|Budapest|Hungarian|forint|Europe
Romania|Bucharest|Romanian|Romanian leu|Europe
Bulgaria|Sofia|Bulgarian|Bulgarian lev|Europe
Greece|Athens|Greek|euro|Europe
Croatia|Zagreb|Croatian|euro|Europe
Serbia|Belgrade|Serbian|Serbian dinar|Europe
Slovenia|Ljubljana|Slovene|euro|Europe
Bosnia and Herzegovina|Sarajevo|Bosnian|convertible mark|Europe
Montenegro|Podgorica|Montenegrin|euro|Europe
North Macedonia|Skopje|Macedonian|Macedonian denar|Europe
Albania|Tirana|Albanian|lek|Europe
Moldova|Chișinău|Romanian|Moldovan leu|Europe
Ukraine|Kyiv|Ukrainian|hryvnia|Europe
Russia|Moscow|Russian|Russian ruble|Europe
Belarus|Minsk|Belarusian|Belarusian ruble|Europe
Lithuania|Vilnius|Lithuanian|euro|Europe
Latvia|Riga|Latvian|euro|Europe
Estonia|Tallinn|Estonian|euro|Europe
Malta|Valletta|Maltese|euro|Europe
Turkey|Ankara|Turkish|Turkish lira|Asia
Georgia|Tbilisi|Georgian|Georgian lari|Asia
Armenia|Yerevan|Armenian|Armenian dram|Asia
Israel|Jerusalem|Hebrew|Israeli new shekel|Asia
Lebanon|Beirut|Arabic|Lebanese pound|Asia
Syria|Damascus|Arabic|Syrian pound|Asia
Jordan|Amman|Arabic|Jordanian dinar|Asia
Iraq|Baghdad|Arabic|Iraqi dinar|Asia
Iran|Tehran|Persian|Iranian rial|Asia
Saudi Arabia|Riyadh|Arabic|Saudi riyal|Asia
Yemen|Sanaa|Arabic|Yemeni rial|Asia
Oman|Muscat|Arabic|Omani rial|Asia
United Arab Emirates|Abu Dhabi|Arabic|UAE dirham|Asia
Qatar|Doha|Arabic|Qatari riyal|Asia
Kuwait|Kuwait City|Arabic|Kuwaiti dinar|Asia
Afghanistan|Kabul|Pashto|afghani|Asia
Pakistan|Islamabad|Urdu|Pakistani rupee|Asia
India|New Delhi|Hindi|Indian rupee|Asia
Nepal|Kathmandu|Nepali|Nepalese rupee|Asia
Bangladesh|Dhaka|Bengali|taka|Asia
Sri Lanka|Sri Jayawardenepura Kotte|Sinhala|Sri Lankan rupee|Asia
China|Beijing|Mandarin Chinese|renminbi|Asia
Mongolia|Ulaanbaatar|Mongolian|tögrög|Asia
Japan|Tokyo|Japanese|Japanese yen|Asia
South Korea|Seoul|Korean|South Korean won|Asia
North Korea|Pyongyang|Korean|North Korean won|Asia
Vietnam|Hanoi|Vietnamese|Vietnamese đồng|Asia
Thailand|Bangkok|Thai|Thai baht|Asia
Laos|Vientiane|Lao|kip|Asia
Cambodia|Phnom Penh|Khmer|riel|Asia
Myanmar|Naypyidaw|Burmese|kyat|Asia
Malaysia|Kuala Lumpur|Malay|Malaysian ringgit|Asia
Indonesia|Jakarta|Indonesian|Indonesian rupiah|Asia
Philippines|Manila|Filipino|Philippine peso|Asia
Kazakhstan|Astana|Kazakh|tenge|Asia
Uzbekistan|Tashkent|Uzbek|Uzbek som|Asia
Egypt|Cairo|Arabic|Egyptian pound|Africa
Libya|Tripoli|Arabic|Libyan dinar|Africa
Tunisia|Tunis|Arabic|Tunisian dinar|Africa
Algeria|Algiers|Arabic|Algerian dinar|Africa
Morocco|Rabat|Arabic|Moroccan dirham|Africa
Sudan|Khartoum|Arabic|Sudanese pound|Africa
Nigeria|Abuja|English|naira|Africa
Ghana|Accra|English|Ghanaian cedi|Africa
Senegal|Dakar|French|West African CFA franc|Africa
Ivory Coast|Yamoussoukro|French|West African CFA franc|Africa
Cameroon|Yaoundé|French|Central African CFA franc|Africa
Gabon|Libreville|French|Central African CFA franc|Africa
Ethiopia|Addis Ababa|Amharic|birr|Africa
Kenya|Nairobi|Swahili|Kenyan shilling|Africa
Tanzania|Dodoma|Swahili|Tanzanian shilling|Africa
Uganda|Kampala|English|Ugandan shilling|Africa
Rwanda|Kigali|Kinyarwanda|Rwandan franc|Africa
Angola|Luanda|Portuguese|kwanza|Africa
Mozambique|Maputo|Portuguese|metical|Africa
Zambia|Lusaka|English|Zambian kwacha|Africa
Madagascar|Antananarivo|Malagasy|ariary|Africa
South Africa|Pretoria|English|South African rand|Africa
Australia|Canberra|English|Australian dollar|Oceania
New Zealand|Wellington|English|New Zealand dollar|Oceania
Fiji|Suva|English|Fijian dollar|Oceania
""", 5)

# Non-capital cities: city | country  (capitals are added automatically)
CITIES = rows("""
New York City|United States
Los Angeles|United States
Chicago|United States
Houston|United States
Phoenix|United States
Philadelphia|United States
San Antonio|United States
San Diego|United States
Dallas|United States
San Francisco|United States
San Jose|United States
Seattle|United States
Boston|United States
Miami|United States
Atlanta|United States
Denver|United States
Detroit|United States
Minneapolis|United States
Saint Paul|United States
Cleveland|United States
Pittsburgh|United States
Baltimore|United States
St. Louis|United States
New Orleans|United States
Nashville|United States
Memphis|United States
Milwaukee|United States
Portland|United States
Portland, Maine|United States
Las Vegas|United States
Salt Lake City|United States
Oklahoma City|United States
Indianapolis|United States
Orlando|United States
Tampa|United States
Sacramento|United States
Austin|United States
Cincinnati|United States
Kansas City|United States
Buffalo|United States
Green Bay|United States
Cupertino|United States
Mountain View|United States
Menlo Park|United States
Redmond|United States
Santa Clara|United States
Los Gatos|United States
Round Rock|United States
Armonk|United States
Bentonville|United States
Omaha|United States
Hartford|United States
Akron|United States
Oakland|United States
Cambridge, Massachusetts|United States
New Haven|United States
Princeton|United States
Ithaca|United States
Berkeley|United States
Stanford|United States
Pasadena|United States
Ann Arbor|United States
Evanston|United States
Beaverton|United States
Burbank|United States
Dearborn|United States
Honolulu|United States
Anaheim|United States
Inglewood|United States
Carson|United States
Arlington, Texas|United States
Arlington, Virginia|United States
Starbase|United States
Grand Rapids|United States
Oak Park|United States
Ketchum|United States
Salinas|United States
Lorain|United States
Camden|United States
Amherst|United States
Providence|United States
Santa Fe|United States
Waukegan|United States
Bayonne, New Jersey|United States
Joplin|United States
Winston-Salem|United States
Santa Monica|United States
Santa Barbara|United States
Duluth|United States
Tupelo|United States
Gary|United States
Newark|United States
Hoboken|United States
Compton|United States
Beverly Hills|United States
Aberdeen, Washington|United States
Athens, Georgia|United States
Melbourne, Florida|United States
Milan, Ohio|United States
Newark, Delaware|United States
Tallahassee|United States
Knoxville|United States
Modesto|United States
Scranton|United States
Brookline|United States
Mobile|United States
East Lansing|United States
White Plains|United States
Albuquerque|United States
Corvallis|United States
Orono|United States
Auburn|United States
Fayette, New York|United States
Toronto|Canada
Montreal|Canada
Vancouver|Canada
Calgary|Canada
Edmonton|Canada
Winnipeg|Canada
Quebec City|Canada
Waterloo|Canada
Hamilton|Canada
Halifax|Canada
London, Ontario|Canada
Kingston, Ontario|Canada
Guadalajara|Mexico
Monterrey|Mexico
Puebla|Mexico
León|Mexico
São Paulo|Brazil
Rio de Janeiro|Brazil
Salvador|Brazil
Belo Horizonte|Brazil
Porto Alegre|Brazil
Recife|Brazil
Curitiba|Brazil
Santos|Brazil
São Gonçalo|Brazil
São José dos Campos|Brazil
Rosario|Argentina
Córdoba|Argentina
La Plata|Argentina
Mendoza|Argentina
Mar del Plata|Argentina
Bahía Blanca|Argentina
Medellín|Colombia
Cali|Colombia
Barranquilla|Colombia
Cúcuta|Colombia
Aracataca|Colombia
Valparaíso|Chile
Cusco|Peru
Arequipa|Peru
Maracaibo|Venezuela
Salto|Uruguay
Manchester|United Kingdom
Liverpool|United Kingdom
Birmingham|United Kingdom
Leeds|United Kingdom
Glasgow|United Kingdom
Edinburgh|United Kingdom
Cardiff|United Kingdom
Belfast|United Kingdom
Oxford|United Kingdom
Cambridge|United Kingdom
Bristol|United Kingdom
Newcastle upon Tyne|United Kingdom
Sheffield|United Kingdom
Nottingham|United Kingdom
Southampton|United Kingdom
Brighton|United Kingdom
Portsmouth|United Kingdom
Stratford-upon-Avon|United Kingdom
Bath|United Kingdom
York|United Kingdom
Leicester|United Kingdom
Coventry|United Kingdom
Aberdeen|United Kingdom
Exeter|United Kingdom
Canterbury|United Kingdom
Winchester|United Kingdom
Bournemouth|United Kingdom
Scarborough|United Kingdom
Stourbridge|United Kingdom
Shrewsbury|United Kingdom
Northampton|United Kingdom
Grantham|United Kingdom
Guildford|United Kingdom
Bromley|United Kingdom
Salford|United Kingdom
Sunderland|United Kingdom
Durham|United Kingdom
Milton Keynes|United Kingdom
Woking|United Kingdom
Brackley|United Kingdom
Silverstone|United Kingdom
Stevenage|United Kingdom
South Shields|United Kingdom
Newbury|United Kingdom
Epworth|United Kingdom
Grove|United Kingdom
Cork|Ireland
Galway|Ireland
Limerick|Ireland
Marseille|France
Lyon|France
Toulouse|France
Nice|France
Bordeaux|France
Lille|France
Strasbourg|France
Nantes|France
Montpellier|France
Rouen|France
Amiens|France
Besançon|France
Laval|France
Saumur|France
Roubaix|France
Boulogne-Billancourt|France
Clermont-Ferrand|France
Munich|Germany
Hamburg|Germany
Frankfurt|Germany
Cologne|Germany
Stuttgart|Germany
Düsseldorf|Germany
Dortmund|Germany
Leipzig|Germany
Dresden|Germany
Bremen|Germany
Hanover|Germany
Nuremberg|Germany
Bonn|Germany
Heidelberg|Germany
Göttingen|Germany
Tübingen|Germany
Wolfsburg|Germany
Ulm|Germany
Gelsenkirchen|Germany
Mönchengladbach|Germany
Herzogenaurach|Germany
Walldorf|Germany
Leverkusen|Germany
Lübeck|Germany
Weimar|Germany
Augsburg|Germany
Aachen|Germany
Kiel|Germany
Würzburg|Germany
Regensburg|Germany
Erlangen|Germany
Eisenach|Germany
Osnabrück|Germany
Calw|Germany
Karlsruhe|Germany
Braunschweig|Germany
Ludwigshafen|Germany
Freiburg|Germany
Mannheim|Germany
Eisleben|Germany
Wittenberg|Germany
Milan|Italy
Naples|Italy
Turin|Italy
Florence|Italy
Venice|Italy
Bologna|Italy
Genoa|Italy
Palermo|Italy
Pisa|Italy
Ravenna|Italy
Modena|Italy
Maranello|Italy
Lucca|Italy
Rimini|Italy
Siena|Italy
Alessandria|Italy
Cagliari|Italy
Barcelona|Spain
Valencia|Spain
Seville|Spain
Bilbao|Spain
Málaga|Spain
Zaragoza|Spain
San Sebastián|Spain
Granada|Spain
Oviedo|Spain
Santander|Spain
Salamanca|Spain
Arteixo|Spain
Villarreal|Spain
Manacor|Spain
El Palmar|Spain
Alcalá de Henares|Spain
Porto|Portugal
Braga|Portugal
Coimbra|Portugal
Funchal|Portugal
Rotterdam|Netherlands
The Hague|Netherlands
Utrecht|Netherlands
Eindhoven|Netherlands
Leiden|Netherlands
Delft|Netherlands
Breda|Netherlands
Veldhoven|Netherlands
Antwerp|Belgium
Ghent|Belgium
Liège|Belgium
Bruges|Belgium
Leuven|Belgium
Hasselt|Belgium
Zurich|Switzerland
Geneva|Switzerland
Basel|Switzerland
Lausanne|Switzerland
Vevey|Switzerland
Montreux|Switzerland
Locarno|Switzerland
Salzburg|Austria
Graz|Austria
Innsbruck|Austria
Linz|Austria
Gothenburg|Sweden
Malmö|Sweden
Uppsala|Sweden
Lund|Sweden
Vimmerby|Sweden
Bergen|Norway
Trondheim|Norway
Stavanger|Norway
Drammen|Norway
Skien|Norway
Aarhus|Denmark
Odense|Denmark
Billund|Denmark
Espoo|Finland
Tampere|Finland
Turku|Finland
Kraków|Poland
Gdańsk|Poland
Wrocław|Poland
Łódź|Poland
Poznań|Poland
Toruń|Poland
Brno|Czech Republic
Debrecen|Hungary
Cluj-Napoca|Romania
Novi Sad|Serbia
Split|Croatia
Zadar|Croatia
Thessaloniki|Greece
Heraklion|Greece
Kharkiv|Ukraine
Odesa|Ukraine
Lviv|Ukraine
Kryvyi Rih|Ukraine
Saint Petersburg|Russia
Kazan|Russia
Novosibirsk|Russia
Yekaterinburg|Russia
Sochi|Russia
Taganrog|Russia
Oryol|Russia
Istanbul|Turkey
Izmir|Turkey
Tel Aviv|Israel
Haifa|Israel
Acre|Israel
Alexandria|Egypt
Casablanca|Morocco
Marrakesh|Morocco
Lagos|Nigeria
Ibadan|Nigeria
Abeokuta|Nigeria
Enugu|Nigeria
Kano|Nigeria
Port Harcourt|Nigeria
Kumasi|Ghana
Mombasa|Kenya
Dar es Salaam|Tanzania
Zanzibar City|Tanzania
Abidjan|Ivory Coast
Douala|Cameroon
Johannesburg|South Africa
Cape Town|South Africa
Durban|South Africa
Bloemfontein|South Africa
Jeddah|Saudi Arabia
Mecca|Saudi Arabia
Medina|Saudi Arabia
Dhahran|Saudi Arabia
Dubai|United Arab Emirates
Isfahan|Iran
Aden|Yemen
Mumbai|India
Kolkata|India
Chennai|India
Bangalore|India
Hyderabad|India
Pune|India
Ahmedabad|India
Jaipur|India
Nagpur|India
Ranchi|India
Indore|India
Varanasi|India
Madurai|India
Prayagraj|India
Porbandar|India
Bodh Gaya|India
Kushinagar|India
Karachi|Pakistan
Lahore|Pakistan
Peshawar|Pakistan
Nankana Sahib|Pakistan
Kartarpur|Pakistan
Chittagong|Bangladesh
Lumbini|Nepal
Colombo|Sri Lanka
Shanghai|China
Shenzhen|China
Guangzhou|China
Hangzhou|China
Chengdu|China
Wuhan|China
Tianjin|China
Nanjing|China
Xi'an|China
Hong Kong|China
Shenyang|China
Shaoxing|China
Qufu|China
Osaka|Japan
Kyoto|Japan
Yokohama|Japan
Nagoya|Japan
Kobe|Japan
Sapporo|Japan
Fukuoka|Japan
Hiroshima|Japan
Nagasaki|Japan
Kawasaki|Japan
Hamamatsu|Japan
Toyota|Japan
Kadoma|Japan
Busan|South Korea
Suwon|South Korea
Incheon|South Korea
Daegu|South Korea
Ulsan|South Korea
Ho Chi Minh City|Vietnam
Chiang Mai|Thailand
Surabaya|Indonesia
Bandung|Indonesia
Cebu City|Philippines
Muar|Malaysia
Sydney|Australia
Melbourne|Australia
Brisbane|Australia
Perth|Australia
Adelaide|Australia
Auckland|New Zealand
Christchurch|New Zealand
Hamilton, New Zealand|New Zealand
""", 2)

# Athletes: name | sport | position | team | birthplace | citizenship
ATHLETES = rows("""
Lionel Messi|football|forward|Inter Miami|Rosario|Argentina
Cristiano Ronaldo|football|forward|Al Nassr|Funchal|Portugal
Kylian Mbappé|football|forward|Real Madrid|Paris|France
Erling Haaland|football|striker|Manchester City|Leeds|Norway
Kevin De Bruyne|football|midfielder|Napoli|Ghent|Belgium
Mohamed Salah|football|winger|Liverpool FC||Egypt
Sadio Mané|football|winger|Al Nassr||Senegal
Robert Lewandowski|football|striker|FC Barcelona|Warsaw|Poland
Luka Modrić|football|midfielder|AC Milan|Zadar|Croatia
Harry Kane|football|striker|Bayern Munich|London|United Kingdom
Jude Bellingham|football|midfielder|Real Madrid|Stourbridge|United Kingdom
Vinícius Júnior|football|winger|Real Madrid|São Gonçalo|Brazil
Virgil van Dijk|football|defender|Liverpool FC|Breda|Netherlands
Karim Benzema|football|striker|Al-Ittihad|Lyon|France
Antoine Griezmann|football|forward|Atlético Madrid||France
N'Golo Kanté|football|midfielder|Al-Ittihad|Paris|France
Manuel Neuer|football|goalkeeper|Bayern Munich|Gelsenkirchen|Germany
Thomas Müller|football|forward|Vancouver Whitecaps||Germany
Joshua Kimmich|football|midfielder|Bayern Munich||Germany
Jamal Musiala|football|midfielder|Bayern Munich|Stuttgart|Germany
Florian Wirtz|football|midfielder|Liverpool FC||Germany
Kai Havertz|football|forward|Arsenal|Aachen|Germany
Bukayo Saka|football|winger|Arsenal|London|United Kingdom
Martin Ødegaard|football|midfielder|Arsenal|Drammen|Norway
Declan Rice|football|midfielder|Arsenal|London|United Kingdom
Bruno Fernandes|football|midfielder|Manchester United||Portugal
Marcus Rashford|football|forward|FC Barcelona|Manchester|United Kingdom
Phil Foden|football|midfielder|Manchester City||United Kingdom
Rodri|football|midfielder|Manchester City|Madrid|Spain
Bernardo Silva|football|midfielder|Manchester City|Lisbon|Portugal
Rúben Dias|football|defender|Manchester City||Portugal
Son Heung-min|football|forward|Los Angeles FC||South Korea
Pedri|football|midfielder|FC Barcelona||Spain
Gavi|football|midfielder|FC Barcelona||Spain
Lamine Yamal|football|winger|FC Barcelona||Spain
Frenkie de Jong|football|midfielder|FC Barcelona||Netherlands
Raphinha|football|winger|FC Barcelona|Porto Alegre|Brazil
Marc-André ter Stegen|football|goalkeeper|FC Barcelona|Mönchengladbach|Germany
Thibaut Courtois|football|goalkeeper|Real Madrid||Belgium
Federico Valverde|football|midfielder|Real Madrid|Montevideo|Uruguay
Rodrygo|football|winger|Real Madrid||Brazil
Antonio Rüdiger|football|defender|Real Madrid|Berlin|Germany
Trent Alexander-Arnold|football|defender|Real Madrid|Liverpool|United Kingdom
Achraf Hakimi|football|defender|Paris Saint-Germain|Madrid|Morocco
Ousmane Dembélé|football|winger|Paris Saint-Germain||France
Gianluigi Donnarumma|football|goalkeeper|Manchester City||Italy
Marquinhos|football|defender|Paris Saint-Germain|São Paulo|Brazil
Lautaro Martínez|football|striker|Inter Milan|Bahía Blanca|Argentina
Lisandro Martínez|football|defender|Manchester United||Argentina
Emiliano Martínez|football|goalkeeper|Aston Villa|Mar del Plata|Argentina
Nicolò Barella|football|midfielder|Inter Milan|Cagliari|Italy
Rafael Leão|football|winger|AC Milan||Portugal
Victor Osimhen|football|striker|Galatasaray|Lagos|Nigeria
Khvicha Kvaratskhelia|football|winger|Paris Saint-Germain|Tbilisi|Georgia
Dušan Vlahović|football|striker|Juventus|Belgrade|Serbia
Paulo Dybala|football|forward|AS Roma||Argentina
Romelu Lukaku|football|striker|Napoli|Antwerp|Belgium
Ángel Di María|football|winger|Rosario Central|Rosario|Argentina
Julián Álvarez|football|forward|Atlético Madrid||Argentina
Enzo Fernández|football|midfielder|Chelsea||Argentina
Alexis Mac Allister|football|midfielder|Liverpool FC||Argentina
Cole Palmer|football|midfielder|Chelsea|Manchester|United Kingdom
Moisés Caicedo|football|midfielder|Chelsea||Ecuador
Christian Pulisic|football|winger|AC Milan||United States
Weston McKennie|football|midfielder|Juventus||United States
Alphonso Davies|football|defender|Bayern Munich||Canada
Jonathan David|football|striker|Juventus|New York City|Canada
Luis Suárez|football|striker|Inter Miami|Salto|Uruguay
Sergio Busquets|football|midfielder|Inter Miami||Spain
Jordi Alba|football|defender|Inter Miami||Spain
Edinson Cavani|football|striker|Boca Juniors|Salto|Uruguay
Darwin Núñez|football|striker|Al-Hilal||Uruguay
Luis Díaz|football|winger|Bayern Munich||Colombia
James Rodríguez|football|midfielder|Club León|Cúcuta|Colombia
Hakan Çalhanoğlu|football|midfielder|Inter Milan|Mannheim|Turkey
Granit Xhaka|football|midfielder|Sunderland AFC|Basel|Switzerland
Ivan Perišić|football|winger|PSV Eindhoven|Split|Croatia
Joško Gvardiol|football|defender|Manchester City|Zagreb|Croatia
Mateo Kovačić|football|midfielder|Manchester City|Linz|Croatia
Kim Min-jae|football|defender|Bayern Munich||South Korea
Takefusa Kubo|football|winger|Real Sociedad|Kawasaki|Japan
Kaoru Mitoma|football|winger|Brighton & Hove Albion|Kawasaki|Japan
Wataru Endo|football|midfielder|Liverpool FC|Yokohama|Japan
Riyad Mahrez|football|winger|Al-Ahli Saudi||Algeria
Pierre-Emerick Aubameyang|football|striker|Olympique de Marseille|Laval|Gabon
André Onana|football|goalkeeper|Manchester United||Cameroon
Alisson Becker|football|goalkeeper|Liverpool FC||Brazil
Casemiro|football|midfielder|Manchester United||Brazil
William Saliba|football|defender|Arsenal||France
Aurélien Tchouaméni|football|midfielder|Real Madrid|Rouen|France
Eduardo Camavinga|football|midfielder|Real Madrid||France
Theo Hernández|football|defender|Al-Hilal|Marseille|France
Mike Maignan|football|goalkeeper|AC Milan||France
Jan Oblak|football|goalkeeper|Atlético Madrid||Slovenia
Alexander Isak|football|striker|Liverpool FC||Sweden
Dejan Kulusevski|football|winger|Tottenham Hotspur|Stockholm|Sweden
Viktor Gyökeres|football|striker|Arsenal|Stockholm|Sweden
Rasmus Højlund|football|striker|Napoli|Copenhagen|Denmark
Christian Eriksen|football|midfielder|VfL Wolfsburg||Denmark
Kasper Schmeichel|football|goalkeeper|Celtic|Copenhagen|Denmark
Xavi Simons|football|midfielder|Tottenham Hotspur|Amsterdam|Netherlands
Cody Gakpo|football|forward|Liverpool FC|Eindhoven|Netherlands
Memphis Depay|football|forward|Corinthians||Netherlands
Bruno Guimarães|football|midfielder|Newcastle United|Rio de Janeiro|Brazil
Gabriel Martinelli|football|winger|Arsenal||Brazil
Gabriel Jesus|football|striker|Arsenal|São Paulo|Brazil
Gabriel Magalhães|football|defender|Arsenal|São Paulo|Brazil
Thiago Silva|football|defender|Fluminense|Rio de Janeiro|Brazil
Endrick|football|striker|Real Madrid||Brazil
Mason Mount|football|midfielder|Manchester United|Portsmouth|United Kingdom
Jack Grealish|football|midfielder|Everton|Birmingham|United Kingdom
Ollie Watkins|football|striker|Aston Villa||United Kingdom
Jordan Pickford|football|goalkeeper|Everton||United Kingdom
Harry Maguire|football|defender|Manchester United|Sheffield|United Kingdom
Raheem Sterling|football|winger|Chelsea|Kingston|United Kingdom
Andrew Robertson|football|defender|Liverpool FC|Glasgow|United Kingdom
Scott McTominay|football|midfielder|Napoli||United Kingdom
Federico Chiesa|football|winger|Liverpool FC|Genoa|Italy
Sandro Tonali|football|midfielder|Newcastle United||Italy
Alessandro Bastoni|football|defender|Inter Milan||Italy
Ciro Immobile|football|striker|Bologna FC||Italy
LeBron James|basketball|small forward|Los Angeles Lakers|Akron|United States
Stephen Curry|basketball|point guard|Golden State Warriors|Akron|United States
Kevin Durant|basketball|small forward|Houston Rockets|Washington, D.C.|United States
Giannis Antetokounmpo|basketball|power forward|Milwaukee Bucks|Athens|Greece
Nikola Jokić|basketball|center|Denver Nuggets||Serbia
Luka Dončić|basketball|point guard|Los Angeles Lakers|Ljubljana|Slovenia
Joel Embiid|basketball|center|Philadelphia 76ers|Yaoundé|Cameroon
Jayson Tatum|basketball|small forward|Boston Celtics|St. Louis|United States
Jaylen Brown|basketball|shooting guard|Boston Celtics||United States
Shai Gilgeous-Alexander|basketball|point guard|Oklahoma City Thunder|Hamilton|Canada
Victor Wembanyama|basketball|center|San Antonio Spurs||France
Anthony Davis|basketball|power forward|Dallas Mavericks|Chicago|United States
Anthony Edwards|basketball|shooting guard|Minnesota Timberwolves|Atlanta|United States
Kawhi Leonard|basketball|small forward|Los Angeles Clippers|Los Angeles|United States
James Harden|basketball|shooting guard|Los Angeles Clippers|Los Angeles|United States
Damian Lillard|basketball|point guard|Portland Trail Blazers|Oakland|United States
Devin Booker|basketball|shooting guard|Phoenix Suns|Grand Rapids|United States
Jimmy Butler|basketball|small forward|Golden State Warriors|Houston|United States
Kyrie Irving|basketball|point guard|Dallas Mavericks|Melbourne|United States
Ja Morant|basketball|point guard|Memphis Grizzlies||United States
Zion Williamson|basketball|power forward|New Orleans Pelicans||United States
Donovan Mitchell|basketball|shooting guard|Cleveland Cavaliers||United States
Trae Young|basketball|point guard|Atlanta Hawks||United States
Jalen Brunson|basketball|point guard|New York Knicks||United States
Karl-Anthony Towns|basketball|center|New York Knicks||United States
Domantas Sabonis|basketball|center|Sacramento Kings|Portland|Lithuania
Rudy Gobert|basketball|center|Minnesota Timberwolves||France
Pascal Siakam|basketball|power forward|Indiana Pacers|Douala|Cameroon
Lauri Markkanen|basketball|power forward|Utah Jazz||Finland
Paolo Banchero|basketball|power forward|Orlando Magic|Seattle|United States
Chet Holmgren|basketball|center|Oklahoma City Thunder|Minneapolis|United States
Tyrese Haliburton|basketball|point guard|Indiana Pacers||United States
Bam Adebayo|basketball|center|Miami Heat||United States
Kristaps Porziņģis|basketball|center|Atlanta Hawks||Latvia
Alperen Şengün|basketball|center|Houston Rockets||Turkey
Shohei Ohtani|baseball|designated hitter|Los Angeles Dodgers||Japan
Aaron Judge|baseball|right fielder|New York Yankees||United States
Mike Trout|baseball|center fielder|Los Angeles Angels||United States
Mookie Betts|baseball|shortstop|Los Angeles Dodgers|Nashville|United States
Juan Soto|baseball|right fielder|New York Mets|Santo Domingo|Dominican Republic
Bryce Harper|baseball|first baseman|Philadelphia Phillies|Las Vegas|United States
Freddie Freeman|baseball|first baseman|Los Angeles Dodgers||United States
Yoshinobu Yamamoto|baseball|pitcher|Los Angeles Dodgers||Japan
Ronald Acuña Jr.|baseball|right fielder|Atlanta Braves||Venezuela
Vladimir Guerrero Jr.|baseball|first baseman|Toronto Blue Jays|Montreal|Dominican Republic
Fernando Tatis Jr.|baseball|right fielder|San Diego Padres||Dominican Republic
Gerrit Cole|baseball|pitcher|New York Yankees||United States
Clayton Kershaw|baseball|pitcher|Los Angeles Dodgers|Dallas|United States
Pete Alonso|baseball|first baseman|New York Mets|Tampa|United States
José Altuve|baseball|second baseman|Houston Astros||Venezuela
Patrick Mahomes|American football|quarterback|Kansas City Chiefs||United States
Travis Kelce|American football|tight end|Kansas City Chiefs||United States
Josh Allen|American football|quarterback|Buffalo Bills||United States
Lamar Jackson|American football|quarterback|Baltimore Ravens||United States
Joe Burrow|American football|quarterback|Cincinnati Bengals||United States
Jalen Hurts|American football|quarterback|Philadelphia Eagles|Houston|United States
Justin Jefferson|American football|wide receiver|Minnesota Vikings||United States
Aaron Rodgers|American football|quarterback|Pittsburgh Steelers||United States
Christian McCaffrey|American football|running back|San Francisco 49ers||United States
Saquon Barkley|American football|running back|Philadelphia Eagles|New York City|United States
Tyreek Hill|American football|wide receiver|Miami Dolphins||United States
Micah Parsons|American football|linebacker|Green Bay Packers||United States
T. J. Watt|American football|linebacker|Pittsburgh Steelers||United States
Dak Prescott|American football|quarterback|Dallas Cowboys||United States
Brock Purdy|American football|quarterback|San Francisco 49ers||United States
Connor McDavid|ice hockey|center|Edmonton Oilers||Canada
Sidney Crosby|ice hockey|center|Pittsburgh Penguins|Halifax|Canada
Alexander Ovechkin|ice hockey|left winger|Washington Capitals|Moscow|Russia
Auston Matthews|ice hockey|center|Toronto Maple Leafs||United States
Nathan MacKinnon|ice hockey|center|Colorado Avalanche|Halifax|Canada
Leon Draisaitl|ice hockey|center|Edmonton Oilers|Cologne|Germany
Nikita Kucherov|ice hockey|right winger|Tampa Bay Lightning||Russia
Cale Makar|ice hockey|defenceman|Colorado Avalanche|Calgary|Canada
Igor Shesterkin|ice hockey|goaltender|New York Rangers|Moscow|Russia
Mitch Marner|ice hockey|right winger|Vegas Golden Knights||Canada
Kirill Kaprizov|ice hockey|left winger|Minnesota Wild||Russia
David Pastrňák|ice hockey|right winger|Boston Bruins||Czech Republic
Virat Kohli|cricket|batsman|Royal Challengers Bengaluru|New Delhi|India
Rohit Sharma|cricket|batsman|Mumbai Indians|Nagpur|India
MS Dhoni|cricket|wicket-keeper|Chennai Super Kings|Ranchi|India
Jasprit Bumrah|cricket|bowler|Mumbai Indians|Ahmedabad|India
Babar Azam|cricket|batsman|Peshawar Zalmi|Lahore|Pakistan
Joe Root|cricket|batsman|Yorkshire County Cricket Club|Sheffield|United Kingdom
Ben Stokes|cricket|all-rounder|Durham County Cricket Club|Christchurch|United Kingdom
Pat Cummins|cricket|bowler|Sunrisers Hyderabad||Australia
Rashid Khan|cricket|bowler|Gujarat Titans||Afghanistan
Kagiso Rabada|cricket|bowler|Gujarat Titans|Johannesburg|South Africa
Max Verstappen|motor racing||Red Bull Racing|Hasselt|Netherlands
Lewis Hamilton|motor racing||Scuderia Ferrari|Stevenage|United Kingdom
Lando Norris|motor racing||McLaren|Bristol|United Kingdom
Oscar Piastri|motor racing||McLaren|Melbourne|Australia
George Russell|motor racing||Mercedes-AMG Petronas F1 Team||United Kingdom
Fernando Alonso|motor racing||Aston Martin Aramco F1 Team|Oviedo|Spain
Carlos Sainz Jr.|motor racing||Williams Racing|Madrid|Spain
Novak Djokovic|tennis|||Belgrade|Serbia
Carlos Alcaraz|tennis|||El Palmar|Spain
Jannik Sinner|tennis||||Italy
Rafael Nadal|tennis|||Manacor|Spain
Roger Federer|tennis|||Basel|Switzerland
Serena Williams|tennis||||United States
Venus Williams|tennis||||United States
Naomi Osaka|tennis|||Osaka|Japan
Iga Świątek|tennis|||Warsaw|Poland
Aryna Sabalenka|tennis|||Minsk|Belarus
Coco Gauff|tennis|||Atlanta|United States
Andy Murray|tennis|||Glasgow|United Kingdom
Daniil Medvedev|tennis|||Moscow|Russia
Alexander Zverev|tennis|||Hamburg|Germany
""", 6)

# Native language overrides for athletes/musicians whose country default is wrong or unclear.
LANG_OVERRIDE = {
    'Granit Xhaka': 'Albanian', 'Bad Bunny': 'Spanish', 'Celine Dion': 'French',
    'Stromae': 'French', 'Romelu Lukaku': 'French', 'Achraf Hakimi': 'Spanish',
    'Yo-Yo Ma': 'English', 'Flea': 'English', 'Angus Young': 'English',
    'Vladimir Guerrero Jr.': 'Spanish', 'Kevin De Bruyne': 'Dutch',
}
NO_DERIVED_LANG = {'India', 'South Africa', 'Nigeria', 'Cameroon', 'Switzerland', 'Belgium',
                   'Afghanistan', 'Pakistan', 'Ghana', 'Uganda', 'Zambia', 'Kenya'}

# Writers: name | birthplace | place of death | citizenship | native language | occupation | educated at | award
WRITERS = rows("""
William Shakespeare|Stratford-upon-Avon|Stratford-upon-Avon|United Kingdom|English|playwright||
Charles Dickens|Portsmouth||United Kingdom|English|novelist||
Jane Austen||Winchester|United Kingdom|English|novelist||
George Orwell||London|United Kingdom|English|novelist||
Virginia Woolf|London||United Kingdom|English|novelist||
J. K. Rowling|||United Kingdom|English|novelist|University of Exeter|
J. R. R. Tolkien|Bloemfontein|Bournemouth|United Kingdom|English|novelist|University of Oxford|
C. S. Lewis|Belfast|Oxford|United Kingdom|English|novelist|University of Oxford|
Agatha Christie|||United Kingdom|English|novelist||
Arthur Conan Doyle|Edinburgh||United Kingdom|English|novelist|University of Edinburgh|
Mary Shelley|London|London|United Kingdom|English|novelist||
Percy Bysshe Shelley|||United Kingdom|English|poet|University of Oxford|
Emily Brontë|||United Kingdom|English|novelist||
Charlotte Brontë|||United Kingdom|English|novelist||
Anne Brontë||Scarborough|United Kingdom|English|novelist||
Oscar Wilde|Dublin|Paris|Ireland|English|playwright|Trinity College Dublin|
James Joyce|Dublin|Zurich|Ireland|English|novelist|University College Dublin|
Samuel Beckett|Dublin|Paris|Ireland|English|playwright|Trinity College Dublin|Nobel Prize in Literature
W. B. Yeats|Dublin||Ireland|English|poet||Nobel Prize in Literature
Seamus Heaney||Dublin|Ireland|English|poet|Queen's University Belfast|Nobel Prize in Literature
Jonathan Swift|Dublin|Dublin|Ireland|English|writer|Trinity College Dublin|
Bram Stoker|Dublin|London|Ireland|English|novelist|Trinity College Dublin|
Ernest Hemingway|Oak Park|Ketchum|United States|English|novelist||Nobel Prize in Literature
F. Scott Fitzgerald|Saint Paul|Los Angeles|United States|English|novelist|Princeton University|
William Faulkner|||United States|English|novelist||Nobel Prize in Literature
John Steinbeck|Salinas|New York City|United States|English|novelist|Stanford University|Nobel Prize in Literature
Toni Morrison|Lorain|New York City|United States|English|novelist|Howard University|Nobel Prize in Literature
Harper Lee|||United States|English|novelist||Pulitzer Prize for Fiction
Edgar Allan Poe|Boston|Baltimore|United States|English|poet||
Herman Melville|New York City|New York City|United States|English|novelist||
Walt Whitman||Camden|United States|English|poet||
Emily Dickinson|Amherst|Amherst|United States|English|poet||
Stephen King|Portland, Maine||United States|English|novelist|University of Maine|
J. D. Salinger|New York City||United States|English|novelist||
Kurt Vonnegut|Indianapolis|New York City|United States|English|novelist|Cornell University|
Cormac McCarthy|Providence|Santa Fe|United States|English|novelist||Pulitzer Prize for Fiction
Ray Bradbury|Waukegan|Los Angeles|United States|English|novelist||
George R. R. Martin|Bayonne, New Jersey||United States|English|novelist|Northwestern University|
Dan Brown|||United States|English|novelist||
Suzanne Collins|Hartford||United States|English|novelist||
John Grisham|||United States|English|novelist||
Maya Angelou|St. Louis|Winston-Salem|United States|English|poet||
Sylvia Plath|Boston|London|United States|English|poet||Pulitzer Prize for Poetry
Robert Frost|San Francisco|Boston|United States|English|poet||Pulitzer Prize for Poetry
Langston Hughes|Joplin|New York City|United States|English|poet||
Isaac Asimov||New York City|United States|English|writer|Columbia University|
Khaled Hosseini|Kabul||United States|English|novelist||
Margaret Atwood|Ottawa||Canada|English|novelist|University of Toronto|Booker Prize
Alice Munro|||Canada|English|short story writer||Nobel Prize in Literature
Leo Tolstoy|||Russia|Russian|novelist||
Fyodor Dostoevsky|Moscow|Saint Petersburg|Russia|Russian|novelist||
Anton Chekhov|Taganrog||Russia|Russian|playwright||
Alexander Pushkin|Moscow|Saint Petersburg|Russia|Russian|poet||
Nikolai Gogol||Moscow|Russia|Russian|novelist||
Ivan Turgenev|Oryol||Russia|Russian|novelist||
Vladimir Nabokov|Saint Petersburg|Montreux|United States|Russian|novelist|University of Cambridge|
Mikhail Bulgakov|Kyiv|Moscow|Russia|Russian|novelist||
Boris Pasternak|Moscow||Russia|Russian|poet||Nobel Prize in Literature
Victor Hugo|Besançon|Paris|France|French|novelist||
Gustave Flaubert|Rouen||France|French|novelist||
Alexandre Dumas|||France|French|novelist||
Albert Camus|||France|French|novelist||Nobel Prize in Literature
Jean-Paul Sartre|Paris|Paris|France|French|philosopher|École normale supérieure|
Marcel Proust|Paris|Paris|France|French|novelist||
Émile Zola|Paris|Paris|France|French|novelist||
Jules Verne|Nantes|Amiens|France|French|novelist||
Molière|Paris|Paris|France|French|playwright||
Simone de Beauvoir|Paris|Paris|France|French|philosopher|University of Paris|
Johann Wolfgang von Goethe|Frankfurt|Weimar|Germany|German|poet|Leipzig University|
Thomas Mann|Lübeck|Zurich|Germany|German|novelist||Nobel Prize in Literature
Heinrich Mann|Lübeck|Santa Monica|Germany|German|novelist||
Franz Kafka|Prague||Czech Republic|German|novelist||
Hermann Hesse|Calw||Germany|German|novelist||Nobel Prize in Literature
Günter Grass|Gdańsk|Lübeck|Germany|German|novelist||Nobel Prize in Literature
Bertolt Brecht|Augsburg|Berlin|Germany|German|playwright||
Erich Maria Remarque|Osnabrück|Locarno|Germany|German|novelist||
Dante Alighieri|Florence|Ravenna|Italy|Italian|poet||
Umberto Eco|Alessandria|Milan|Italy|Italian|novelist|University of Turin|
Italo Calvino||Siena|Italy|Italian|novelist||
Primo Levi|Turin|Turin|Italy|Italian|writer|University of Turin|
Giovanni Boccaccio|||Italy|Italian|writer||
Miguel de Cervantes|Alcalá de Henares|Madrid|Spain|Spanish|novelist||
Federico García Lorca|||Spain|Spanish|poet||
Gabriel García Márquez|Aracataca|Mexico City|Colombia|Spanish|novelist||Nobel Prize in Literature
Jorge Luis Borges|Buenos Aires|Geneva|Argentina|Spanish|short story writer||
Julio Cortázar|Brussels|Paris|Argentina|Spanish|novelist||
Pablo Neruda||Santiago|Chile|Spanish|poet||Nobel Prize in Literature
Isabel Allende|Lima||Chile|Spanish|novelist||
Mario Vargas Llosa|Arequipa|Lima|Peru|Spanish|novelist|National University of San Marcos|Nobel Prize in Literature
Octavio Paz|Mexico City|Mexico City|Mexico|Spanish|poet||Nobel Prize in Literature
Carlos Fuentes|Panama City|Mexico City|Mexico|Spanish|novelist||
Paulo Coelho|Rio de Janeiro||Brazil|Portuguese|novelist||
Jorge Amado||Salvador|Brazil|Portuguese|novelist||
José Saramago|||Portugal|Portuguese|novelist||Nobel Prize in Literature
Fernando Pessoa|Lisbon|Lisbon|Portugal|Portuguese|poet||
Haruki Murakami|Kyoto||Japan|Japanese|novelist|Waseda University|
Yukio Mishima|Tokyo|Tokyo|Japan|Japanese|novelist|University of Tokyo|
Yasunari Kawabata|Osaka||Japan|Japanese|novelist|University of Tokyo|Nobel Prize in Literature
Natsume Sōseki|Tokyo|Tokyo|Japan|Japanese|novelist|University of Tokyo|
Kazuo Ishiguro|Nagasaki||United Kingdom|English|novelist|University of Kent|Nobel Prize in Literature
Salman Rushdie|Mumbai||United Kingdom|English|novelist|University of Cambridge|Booker Prize
Zadie Smith|London||United Kingdom|English|novelist|University of Cambridge|
Ian McEwan|||United Kingdom|English|novelist||Booker Prize
Hilary Mantel|||United Kingdom|English|novelist||Booker Prize
Neil Gaiman|||United Kingdom|English|novelist||
Terry Pratchett|||United Kingdom|English|novelist||
Douglas Adams|Cambridge|Santa Barbara|United Kingdom|English|novelist|University of Cambridge|
Arthur C. Clarke||Colombo|United Kingdom|English|writer|King's College London|
H. G. Wells|Bromley|London|United Kingdom|English|novelist||
Aldous Huxley||Los Angeles|United Kingdom|English|novelist|University of Oxford|
Lewis Carroll||Guildford|United Kingdom|English|writer|University of Oxford|
Rudyard Kipling|Mumbai|London|United Kingdom|English|writer||Nobel Prize in Literature
Robert Louis Stevenson|Edinburgh||United Kingdom|English|novelist|University of Edinburgh|
Walter Scott|Edinburgh||United Kingdom|English|novelist|University of Edinburgh|
Rabindranath Tagore|Kolkata|Kolkata|India|Bengali|poet||Nobel Prize in Literature
Arundhati Roy|||India|English|novelist||Booker Prize
R. K. Narayan|Chennai|Chennai|India|English|novelist||
Vikram Seth|Kolkata||India|English|novelist|University of Oxford|
Chinua Achebe||Boston|Nigeria|English|novelist|University of Ibadan|
Wole Soyinka|Abeokuta||Nigeria|English|playwright|University of Leeds|Nobel Prize in Literature
Chimamanda Ngozi Adichie|Enugu||Nigeria|English|novelist||
Ngũgĩ wa Thiong'o|||Kenya|Gikuyu|novelist||
Naguib Mahfouz|Cairo|Cairo|Egypt|Arabic|novelist|Cairo University|Nobel Prize in Literature
Orhan Pamuk|Istanbul||Turkey|Turkish|novelist||Nobel Prize in Literature
Lu Xun|Shaoxing|Shanghai|China|Mandarin Chinese|writer||
Mo Yan|||China|Mandarin Chinese|novelist||Nobel Prize in Literature
Henrik Ibsen|Skien|Oslo|Norway|Norwegian|playwright||
Hans Christian Andersen|Odense|Copenhagen|Denmark|Danish|writer||
Astrid Lindgren|Vimmerby|Stockholm|Sweden|Swedish|writer||
August Strindberg|Stockholm|Stockholm|Sweden|Swedish|playwright|Uppsala University|
Wisława Szymborska||Kraków|Poland|Polish|poet|Jagiellonian University|Nobel Prize in Literature
Czesław Miłosz||Kraków|Poland|Polish|poet||Nobel Prize in Literature
Milan Kundera|Brno|Paris|Czech Republic|Czech|novelist||
Václav Havel|Prague||Czech Republic|Czech|playwright||
Nikos Kazantzakis|Heraklion|Freiburg|Greece|Greek|novelist||
""", 8)

# Books: title | author | original language | year first published
BOOKS = rows("""
Hamlet|William Shakespeare|English|1603
Macbeth|William Shakespeare|English|1623
Romeo and Juliet|William Shakespeare|English|1597
Othello|William Shakespeare|English|1622
King Lear|William Shakespeare|English|1608
Oliver Twist|Charles Dickens|English|1838
Great Expectations|Charles Dickens|English|1861
A Tale of Two Cities|Charles Dickens|English|1859
David Copperfield|Charles Dickens|English|1850
A Christmas Carol|Charles Dickens|English|1843
Pride and Prejudice|Jane Austen|English|1813
Emma|Jane Austen|English|1815
Sense and Sensibility|Jane Austen|English|1811
Persuasion|Jane Austen|English|1817
Nineteen Eighty-Four|George Orwell|English|1949
Animal Farm|George Orwell|English|1945
Mrs Dalloway|Virginia Woolf|English|1925
To the Lighthouse|Virginia Woolf|English|1927
Orlando: A Biography|Virginia Woolf|English|1928
Harry Potter and the Philosopher's Stone|J. K. Rowling|English|1997
Harry Potter and the Chamber of Secrets|J. K. Rowling|English|1998
Harry Potter and the Deathly Hallows|J. K. Rowling|English|2007
The Hobbit|J. R. R. Tolkien|English|1937
The Fellowship of the Ring|J. R. R. Tolkien|English|1954
The Silmarillion|J. R. R. Tolkien|English|1977
The Lion, the Witch and the Wardrobe|C. S. Lewis|English|1950
Murder on the Orient Express|Agatha Christie|English|1934
And Then There Were None|Agatha Christie|English|1939
The Murder of Roger Ackroyd|Agatha Christie|English|1926
A Study in Scarlet|Arthur Conan Doyle|English|1887
The Hound of the Baskervilles|Arthur Conan Doyle|English|1902
Frankenstein|Mary Shelley|English|1818
Wuthering Heights|Emily Brontë|English|1847
Jane Eyre|Charlotte Brontë|English|1847
Agnes Grey|Anne Brontë|English|1847
The Tenant of Wildfell Hall|Anne Brontë|English|1848
The Picture of Dorian Gray|Oscar Wilde|English|1890
The Importance of Being Earnest|Oscar Wilde|English|1895
Ulysses|James Joyce|English|1922
Dubliners|James Joyce|English|1914
A Portrait of the Artist as a Young Man|James Joyce|English|1916
Waiting for Godot|Samuel Beckett|French|1952
Endgame|Samuel Beckett|French|1957
Gulliver's Travels|Jonathan Swift|English|1726
Dracula|Bram Stoker|English|1897
The Old Man and the Sea|Ernest Hemingway|English|1952
A Farewell to Arms|Ernest Hemingway|English|1929
For Whom the Bell Tolls|Ernest Hemingway|English|1940
The Sun Also Rises|Ernest Hemingway|English|1926
The Great Gatsby|F. Scott Fitzgerald|English|1925
Tender Is the Night|F. Scott Fitzgerald|English|1934
The Sound and the Fury|William Faulkner|English|1929
As I Lay Dying|William Faulkner|English|1930
The Grapes of Wrath|John Steinbeck|English|1939
Of Mice and Men|John Steinbeck|English|1937
East of Eden|John Steinbeck|English|1952
Beloved|Toni Morrison|English|1987
Song of Solomon|Toni Morrison|English|1977
To Kill a Mockingbird|Harper Lee|English|1960
Go Set a Watchman|Harper Lee|English|2015
The Raven|Edgar Allan Poe|English|1845
Moby-Dick|Herman Melville|English|1851
Leaves of Grass|Walt Whitman|English|1855
The Shining|Stephen King|English|1977
Carrie|Stephen King|English|1974
Misery|Stephen King|English|1987
The Catcher in the Rye|J. D. Salinger|English|1951
Slaughterhouse-Five|Kurt Vonnegut|English|1969
Cat's Cradle|Kurt Vonnegut|English|1963
The Road|Cormac McCarthy|English|2006
Blood Meridian|Cormac McCarthy|English|1985
No Country for Old Men|Cormac McCarthy|English|2005
Fahrenheit 451|Ray Bradbury|English|1953
The Martian Chronicles|Ray Bradbury|English|1950
A Game of Thrones|George R. R. Martin|English|1996
The Da Vinci Code|Dan Brown|English|2003
Angels & Demons|Dan Brown|English|2000
The Hunger Games|Suzanne Collins|English|2008
The Firm|John Grisham|English|1991
A Time to Kill|John Grisham|English|1989
I Know Why the Caged Bird Sings|Maya Angelou|English|1969
The Bell Jar|Sylvia Plath|English|1963
Ariel|Sylvia Plath|English|1965
North of Boston|Robert Frost|English|1914
The Weary Blues|Langston Hughes|English|1926
Foundation|Isaac Asimov|English|1951
I, Robot|Isaac Asimov|English|1950
The Kite Runner|Khaled Hosseini|English|2003
A Thousand Splendid Suns|Khaled Hosseini|English|2007
The Handmaid's Tale|Margaret Atwood|English|1985
Alias Grace|Margaret Atwood|English|1996
The Blind Assassin|Margaret Atwood|English|2000
Runaway|Alice Munro|English|2004
War and Peace|Leo Tolstoy|Russian|1869
Anna Karenina|Leo Tolstoy|Russian|1878
The Death of Ivan Ilyich|Leo Tolstoy|Russian|1886
Crime and Punishment|Fyodor Dostoevsky|Russian|1866
The Brothers Karamazov|Fyodor Dostoevsky|Russian|1880
The Idiot|Fyodor Dostoevsky|Russian|1869
Notes from Underground|Fyodor Dostoevsky|Russian|1864
The Cherry Orchard|Anton Chekhov|Russian|1904
The Seagull|Anton Chekhov|Russian|1896
Three Sisters|Anton Chekhov|Russian|1901
Eugene Onegin|Alexander Pushkin|Russian|1833
Dead Souls|Nikolai Gogol|Russian|1842
Fathers and Sons|Ivan Turgenev|Russian|1862
Lolita|Vladimir Nabokov|English|1955
Pale Fire|Vladimir Nabokov|English|1962
The Master and Margarita|Mikhail Bulgakov|Russian|1967
Doctor Zhivago|Boris Pasternak|Russian|1957
Les Misérables|Victor Hugo|French|1862
The Hunchback of Notre-Dame|Victor Hugo|French|1831
Madame Bovary|Gustave Flaubert|French|1857
The Count of Monte Cristo|Alexandre Dumas|French|1844
The Three Musketeers|Alexandre Dumas|French|1844
The Stranger|Albert Camus|French|1942
The Plague|Albert Camus|French|1947
Nausea|Jean-Paul Sartre|French|1938
No Exit|Jean-Paul Sartre|French|1944
In Search of Lost Time|Marcel Proust|French|1913
Germinal|Émile Zola|French|1885
Twenty Thousand Leagues Under the Seas|Jules Verne|French|1870
Around the World in Eighty Days|Jules Verne|French|1872
Journey to the Center of the Earth|Jules Verne|French|1864
Tartuffe|Molière|French|1664
The Second Sex|Simone de Beauvoir|French|1949
Faust|Johann Wolfgang von Goethe|German|1808
The Sorrows of Young Werther|Johann Wolfgang von Goethe|German|1774
The Magic Mountain|Thomas Mann|German|1924
Buddenbrooks|Thomas Mann|German|1901
Death in Venice|Thomas Mann|German|1912
Man of Straw|Heinrich Mann|German|1918
The Metamorphosis|Franz Kafka|German|1915
The Trial|Franz Kafka|German|1925
The Castle|Franz Kafka|German|1926
Siddhartha|Hermann Hesse|German|1922
Steppenwolf|Hermann Hesse|German|1927
The Glass Bead Game|Hermann Hesse|German|1943
The Tin Drum|Günter Grass|German|1959
Mother Courage and Her Children|Bertolt Brecht|German|1941
All Quiet on the Western Front|Erich Maria Remarque|German|1929
The Divine Comedy|Dante Alighieri|Italian|1320
The Name of the Rose|Umberto Eco|Italian|1980
Foucault's Pendulum|Umberto Eco|Italian|1988
Invisible Cities|Italo Calvino|Italian|1972
If on a winter's night a traveler|Italo Calvino|Italian|1979
If This Is a Man|Primo Levi|Italian|1947
The Periodic Table|Primo Levi|Italian|1975
The Decameron|Giovanni Boccaccio|Italian|1353
Don Quixote|Miguel de Cervantes|Spanish|1605
Blood Wedding|Federico García Lorca|Spanish|1933
One Hundred Years of Solitude|Gabriel García Márquez|Spanish|1967
Love in the Time of Cholera|Gabriel García Márquez|Spanish|1985
Chronicle of a Death Foretold|Gabriel García Márquez|Spanish|1981
Ficciones|Jorge Luis Borges|Spanish|1944
The Aleph|Jorge Luis Borges|Spanish|1949
Hopscotch|Julio Cortázar|Spanish|1963
Twenty Love Poems and a Song of Despair|Pablo Neruda|Spanish|1924
Canto General|Pablo Neruda|Spanish|1950
The House of the Spirits|Isabel Allende|Spanish|1982
The Time of the Hero|Mario Vargas Llosa|Spanish|1963
Conversation in the Cathedral|Mario Vargas Llosa|Spanish|1969
The Feast of the Goat|Mario Vargas Llosa|Spanish|2000
The Labyrinth of Solitude|Octavio Paz|Spanish|1950
The Death of Artemio Cruz|Carlos Fuentes|Spanish|1962
The Alchemist|Paulo Coelho|Portuguese|1988
Captains of the Sands|Jorge Amado|Portuguese|1937
Gabriela, Clove and Cinnamon|Jorge Amado|Portuguese|1958
Blindness|José Saramago|Portuguese|1995
The Book of Disquiet|Fernando Pessoa|Portuguese|1982
Norwegian Wood|Haruki Murakami|Japanese|1987
Kafka on the Shore|Haruki Murakami|Japanese|2002
1Q84|Haruki Murakami|Japanese|2009
The Sound of Waves|Yukio Mishima|Japanese|1954
The Temple of the Golden Pavilion|Yukio Mishima|Japanese|1956
Snow Country|Yasunari Kawabata|Japanese|1937
Thousand Cranes|Yasunari Kawabata|Japanese|1952
Kokoro|Natsume Sōseki|Japanese|1914
I Am a Cat|Natsume Sōseki|Japanese|1905
The Remains of the Day|Kazuo Ishiguro|English|1989
Never Let Me Go|Kazuo Ishiguro|English|2005
Klara and the Sun|Kazuo Ishiguro|English|2021
Midnight's Children|Salman Rushdie|English|1981
The Satanic Verses|Salman Rushdie|English|1988
White Teeth|Zadie Smith|English|2000
Atonement|Ian McEwan|English|2001
Wolf Hall|Hilary Mantel|English|2009
American Gods|Neil Gaiman|English|2001
Coraline|Neil Gaiman|English|2002
The Colour of Magic|Terry Pratchett|English|1983
The Hitchhiker's Guide to the Galaxy|Douglas Adams|English|1979
Childhood's End|Arthur C. Clarke|English|1953
Rendezvous with Rama|Arthur C. Clarke|English|1973
The Time Machine|H. G. Wells|English|1895
The War of the Worlds|H. G. Wells|English|1898
Brave New World|Aldous Huxley|English|1932
Alice's Adventures in Wonderland|Lewis Carroll|English|1865
The Jungle Book|Rudyard Kipling|English|1894
Treasure Island|Robert Louis Stevenson|English|1883
Strange Case of Dr Jekyll and Mr Hyde|Robert Louis Stevenson|English|1886
Ivanhoe|Walter Scott|English|1819
Gitanjali|Rabindranath Tagore|Bengali|1910
The God of Small Things|Arundhati Roy|English|1997
Malgudi Days|R. K. Narayan|English|1943
The Guide|R. K. Narayan|English|1958
A Suitable Boy|Vikram Seth|English|1993
Things Fall Apart|Chinua Achebe|English|1958
No Longer at Ease|Chinua Achebe|English|1960
Death and the King's Horseman|Wole Soyinka|English|1975
Half of a Yellow Sun|Chimamanda Ngozi Adichie|English|2006
Americanah|Chimamanda Ngozi Adichie|English|2013
Petals of Blood|Ngũgĩ wa Thiong'o|English|1977
Weep Not, Child|Ngũgĩ wa Thiong'o|English|1964
Palace Walk|Naguib Mahfouz|Arabic|1956
My Name Is Red|Orhan Pamuk|Turkish|1998
Snow|Orhan Pamuk|Turkish|2002
A Madman's Diary|Lu Xun|Mandarin Chinese|1918
The True Story of Ah Q|Lu Xun|Mandarin Chinese|1922
Red Sorghum|Mo Yan|Mandarin Chinese|1986
A Doll's House|Henrik Ibsen|Norwegian|1879
Peer Gynt|Henrik Ibsen|Norwegian|1867
Hedda Gabler|Henrik Ibsen|Norwegian|1890
The Little Mermaid|Hans Christian Andersen|Danish|1837
The Ugly Duckling|Hans Christian Andersen|Danish|1843
Pippi Longstocking|Astrid Lindgren|Swedish|1945
Miss Julie|August Strindberg|Swedish|1888
The Captive Mind|Czesław Miłosz|Polish|1953
The Unbearable Lightness of Being|Milan Kundera|Czech|1984
The Joke|Milan Kundera|Czech|1967
The Garden Party|Václav Havel|Czech|1963
Zorba the Greek|Nikos Kazantzakis|Greek|1946
""", 4)

# Musicians: name | birthplace | place of death | citizenship | genre | instrument | band
MUSICIANS = rows("""
Taylor Swift|||United States|pop|guitar|
Beyoncé|Houston||United States|R&B||
Adele|London||United Kingdom|soul||
Ed Sheeran|||United Kingdom|pop|guitar|
Elton John|||United Kingdom|rock|piano|
Freddie Mercury|Zanzibar City|London|United Kingdom|rock|piano|Queen
David Bowie|London|New York City|United Kingdom|rock||
Paul McCartney|Liverpool||United Kingdom|rock|bass guitar|The Beatles
John Lennon|Liverpool|New York City|United Kingdom|rock|guitar|The Beatles
George Harrison|Liverpool|Los Angeles|United Kingdom|rock|guitar|The Beatles
Ringo Starr|Liverpool||United Kingdom|rock|drums|The Beatles
Mick Jagger|||United Kingdom|rock||The Rolling Stones
Keith Richards|||United Kingdom|rock|guitar|The Rolling Stones
Jimi Hendrix|Seattle|London|United States|rock|guitar|
Bob Dylan|Duluth||United States|folk|harmonica|
Bruce Springsteen|||United States|rock|guitar|
Elvis Presley|Tupelo|Memphis|United States|rock and roll|guitar|
Elvis Costello|London||United Kingdom|rock|guitar|
Michael Jackson|Gary|Los Angeles|United States|pop||
Prince|Minneapolis||United States|funk|guitar|
Madonna|||United States|pop||
Whitney Houston|Newark|Beverly Hills|United States|R&B||
Frank Sinatra|Hoboken|Los Angeles|United States|jazz||
Louis Armstrong|New Orleans|New York City|United States|jazz|trumpet|
Miles Davis||Santa Monica|United States|jazz|trumpet|
John Coltrane|||United States|jazz|saxophone|
Duke Ellington|Washington, D.C.|New York City|United States|jazz|piano|
Ella Fitzgerald|||United States|jazz||
Aretha Franklin|Memphis|Detroit|United States|soul|piano|
Ray Charles|||United States|soul|piano|
Johnny Cash||Nashville|United States|country|guitar|
Dolly Parton|||United States|country|guitar|
Kurt Cobain||Seattle|United States|grunge|guitar|Nirvana
Eminem|||United States|hip hop||
Jay-Z|New York City||United States|hip hop||
Kendrick Lamar|Compton||United States|hip hop||
Drake|Toronto||Canada|hip hop||
Kanye West|Atlanta||United States|hip hop||
Rihanna|||Barbados|pop||
Shakira|Barranquilla||Colombia|pop||
Bad Bunny|||United States|reggaeton||
Celine Dion|||Canada|pop||
Justin Bieber|London, Ontario||Canada|pop||
Billie Eilish|Los Angeles||United States|pop||
Lady Gaga|New York City||United States|pop|piano|
Bob Marley||Miami|Jamaica|reggae|guitar|
Fela Kuti|Abeokuta|Lagos|Nigeria|Afrobeat|saxophone|
Burna Boy|Port Harcourt||Nigeria|Afrobeats||
Wizkid|Lagos||Nigeria|Afrobeats||
A. R. Rahman|Chennai||India|film score|keyboard|
Ravi Shankar|Varanasi|San Diego|India|Hindustani classical|sitar|
Lata Mangeshkar|Indore|Mumbai|India|Bollywood||
Wolfgang Amadeus Mozart|Salzburg|Vienna|Austria|classical|piano|
Ludwig van Beethoven|Bonn|Vienna|Germany|classical|piano|
Johann Sebastian Bach|Eisenach|Leipzig|Germany|baroque|organ|
Carl Philipp Emanuel Bach|Weimar|Hamburg|Germany|classical|harpsichord|
Johann Strauss II|Vienna|Vienna|Austria|classical|violin|
Richard Strauss|Munich||Germany|classical||
Frédéric Chopin||Paris|Poland|classical|piano|
Pyotr Ilyich Tchaikovsky||Saint Petersburg|Russia|classical||
Antonio Vivaldi|Venice|Vienna|Italy|baroque|violin|
Giuseppe Verdi||Milan|Italy|opera||
Giacomo Puccini|Lucca|Brussels|Italy|opera||
Luciano Pavarotti|Modena|Modena|Italy|opera||
Andrea Bocelli|||Italy|classical crossover||
Edith Piaf|Paris||France|chanson||
Charles Aznavour|Paris||France|chanson||
Stromae|Brussels||Belgium|electronic||
Björk|Reykjavík||Iceland|electronic||
Yo-Yo Ma|Paris||United States|classical|cello|
Lang Lang|Shenyang||China|classical|piano|
Ryuichi Sakamoto|Tokyo|Tokyo|Japan|electronic|piano|
Hans Zimmer|Frankfurt||Germany|film score|synthesizer|
Ennio Morricone|Rome|Rome|Italy|film score|trumpet|
Thom Yorke|||United Kingdom|alternative rock|guitar|Radiohead
Chris Martin|Exeter||United Kingdom|alternative rock|piano|Coldplay
Noel Gallagher|Manchester||United Kingdom|Britpop|guitar|Oasis
Liam Gallagher|Manchester||United Kingdom|Britpop||Oasis
Damon Albarn|London||United Kingdom|Britpop|keyboard|Blur
Alex Turner|Sheffield||United Kingdom|indie rock|guitar|Arctic Monkeys
Bono|Dublin||Ireland|rock||U2
The Edge|London||Ireland|rock|guitar|U2
Dave Grohl|||United States|rock|drums|Foo Fighters
James Hetfield|||United States|heavy metal|guitar|Metallica
Ozzy Osbourne|Birmingham||United Kingdom|heavy metal||Black Sabbath
Robert Plant|||United Kingdom|hard rock||Led Zeppelin
Jimmy Page|London||United Kingdom|hard rock|guitar|Led Zeppelin
Roger Waters|||United Kingdom|progressive rock|bass guitar|Pink Floyd
David Gilmour|Cambridge||United Kingdom|progressive rock|guitar|Pink Floyd
Bruce Dickinson|||United Kingdom|heavy metal||Iron Maiden
Anthony Kiedis|Grand Rapids||United States|funk rock||Red Hot Chili Peppers
Flea|Melbourne||United States|funk rock|bass guitar|Red Hot Chili Peppers
Eddie Vedder|Evanston||United States|grunge|guitar|Pearl Jam
Jim Morrison|Melbourne, Florida|Paris|United States|rock||The Doors
Till Lindemann|Leipzig||Germany|industrial metal||Rammstein
Michael Stipe|||United States|alternative rock||R.E.M.
Joey Ramone|New York City|New York City|United States|punk rock||Ramones
David Byrne|||United States|new wave|guitar|Talking Heads
Julian Casablancas|New York City||United States|indie rock||The Strokes
Steven Tyler|New York City||United States|hard rock||Aerosmith
Billie Joe Armstrong|Oakland||United States|punk rock|guitar|Green Day
Chester Bennington|Phoenix||United States|nu metal||Linkin Park
Adam Levine|Los Angeles||United States|pop rock||Maroon 5
Dan Reynolds|Las Vegas||United States|pop rock||Imagine Dragons
Jack White|Detroit||United States|garage rock|guitar|The White Stripes
Angus Young|Glasgow||Australia|hard rock|guitar|AC/DC
Kevin Parker|Sydney||Australia|psychedelic rock|guitar|Tame Impala
Björn Ulvaeus|Gothenburg||Sweden|pop|guitar|ABBA
Jungkook|Busan||South Korea|K-pop||BTS
Jennie|Seoul||South Korea|K-pop||Blackpink
Damiano David|Rome||Italy|rock||Måneskin
Morten Harket|||Norway|synth-pop||a-ha
Geddy Lee|Toronto||Canada|progressive rock|bass guitar|Rush
Gustavo Cerati|Buenos Aires||Argentina|rock|guitar|Soda Stereo
""", 7)

# Bands: name | city where formed | country | genre
BANDS = rows("""
The Beatles|Liverpool|United Kingdom|rock
The Rolling Stones|London|United Kingdom|rock
Queen|London|United Kingdom|rock
Led Zeppelin|London|United Kingdom|hard rock
Pink Floyd|London|United Kingdom|progressive rock
Radiohead||United Kingdom|alternative rock
Coldplay|London|United Kingdom|alternative rock
Oasis|Manchester|United Kingdom|Britpop
Blur|London|United Kingdom|Britpop
Arctic Monkeys|Sheffield|United Kingdom|indie rock
The Smiths|Manchester|United Kingdom|indie rock
Joy Division|Salford|United Kingdom|post-punk
Black Sabbath|Birmingham|United Kingdom|heavy metal
Iron Maiden|London|United Kingdom|heavy metal
Judas Priest|Birmingham|United Kingdom|heavy metal
The Clash|London|United Kingdom|punk rock
Sex Pistols|London|United Kingdom|punk rock
The Who|London|United Kingdom|rock
Muse||United Kingdom|alternative rock
U2|Dublin|Ireland|rock
The Cranberries|Limerick|Ireland|alternative rock
Nirvana|Aberdeen, Washington|United States|grunge
Pearl Jam|Seattle|United States|grunge
Foo Fighters|Seattle|United States|rock
Metallica|Los Angeles|United States|heavy metal
Guns N' Roses|Los Angeles|United States|hard rock
The Doors|Los Angeles|United States|rock
Red Hot Chili Peppers|Los Angeles|United States|funk rock
Eagles|Los Angeles|United States|rock
R.E.M.|Athens, Georgia|United States|alternative rock
The Velvet Underground|New York City|United States|rock
Ramones|New York City|United States|punk rock
Talking Heads|New York City|United States|new wave
The Strokes|New York City|United States|indie rock
Kiss|New York City|United States|hard rock
Aerosmith|Boston|United States|hard rock
Pixies|Boston|United States|alternative rock
Green Day|Berkeley|United States|punk rock
Linkin Park||United States|nu metal
Maroon 5|Los Angeles|United States|pop rock
Imagine Dragons|Las Vegas|United States|pop rock
The White Stripes|Detroit|United States|garage rock
AC/DC|Sydney|Australia|hard rock
INXS|Sydney|Australia|rock
Tame Impala|Perth|Australia|psychedelic rock
ABBA|Stockholm|Sweden|pop
Kraftwerk|Düsseldorf|Germany|electronic
Rammstein|Berlin|Germany|industrial metal
Scorpions|Hanover|Germany|hard rock
Daft Punk|Paris|France|electronic
Måneskin|Rome|Italy|rock
a-ha|Oslo|Norway|synth-pop
Sigur Rós|Reykjavík|Iceland|post-rock
BTS|Seoul|South Korea|K-pop
Blackpink|Seoul|South Korea|K-pop
Arcade Fire|Montreal|Canada|indie rock
Rush|Toronto|Canada|progressive rock
The Tragically Hip|Kingston, Ontario|Canada|rock
Soda Stereo|Buenos Aires|Argentina|rock
Sepultura|Belo Horizonte|Brazil|thrash metal
""", 4)

# Scientists: name | birthplace | place of death | citizenship | field | educated at | award
SCIENTISTS = rows("""
Albert Einstein|Ulm|Princeton|Germany|physics|ETH Zurich|Nobel Prize in Physics
Isaac Newton||London|United Kingdom|physics|University of Cambridge|
Marie Curie|Warsaw||Poland|physics|University of Paris|Nobel Prize in Physics
Pierre Curie|Paris|Paris|France|physics|University of Paris|Nobel Prize in Physics
Niels Bohr|Copenhagen|Copenhagen|Denmark|physics|University of Copenhagen|Nobel Prize in Physics
Max Planck|Kiel|Göttingen|Germany|physics|Ludwig Maximilian University of Munich|Nobel Prize in Physics
Werner Heisenberg|Würzburg|Munich|Germany|physics|Ludwig Maximilian University of Munich|Nobel Prize in Physics
Erwin Schrödinger|Vienna|Vienna|Austria|physics|University of Vienna|Nobel Prize in Physics
Enrico Fermi|Rome|Chicago|Italy|physics|University of Pisa|Nobel Prize in Physics
Richard Feynman|New York City|Los Angeles|United States|physics|Massachusetts Institute of Technology|Nobel Prize in Physics
Paul Dirac|Bristol|Tallahassee|United Kingdom|physics|University of Cambridge|Nobel Prize in Physics
Stephen Hawking|Oxford|Cambridge|United Kingdom|physics|University of Oxford|
Peter Higgs|Newcastle upon Tyne|Edinburgh|United Kingdom|physics|King's College London|Nobel Prize in Physics
Galileo Galilei|Pisa||Italy|astronomy|University of Pisa|
Johannes Kepler||Regensburg|Germany|astronomy|University of Tübingen|
Nicolaus Copernicus|Toruń||Poland|astronomy|Jagiellonian University|
Charles Darwin|Shrewsbury||United Kingdom|biology|University of Cambridge|
Gregor Mendel||Brno|Austria|genetics|University of Vienna|
Louis Pasteur|||France|microbiology|École normale supérieure|
Alexander Fleming||London|United Kingdom|microbiology||Nobel Prize in Physiology or Medicine
Rosalind Franklin|London|London|United Kingdom|chemistry|University of Cambridge|
Francis Crick|Northampton|San Diego|United Kingdom|molecular biology|University College London|Nobel Prize in Physiology or Medicine
James Watson|Chicago||United States|molecular biology|University of Chicago|Nobel Prize in Physiology or Medicine
Dmitri Mendeleev||Saint Petersburg|Russia|chemistry|Saint Petersburg State University|
Linus Pauling|Portland||United States|chemistry|Oregon State University|Nobel Prize in Chemistry
Alan Turing|London||United Kingdom|computer science|University of Cambridge|
Ada Lovelace|London|London|United Kingdom|mathematics||
Carl Friedrich Gauss|Braunschweig|Göttingen|Germany|mathematics|University of Göttingen|
Leonhard Euler|Basel|Saint Petersburg|Switzerland|mathematics|University of Basel|
Srinivasa Ramanujan|||India|mathematics|University of Cambridge|
John von Neumann|Budapest|Washington, D.C.|United States|mathematics|ETH Zurich|
Kurt Gödel|Brno|Princeton|Austria|mathematics|University of Vienna|
Emmy Noether|Erlangen||Germany|mathematics||
Nikola Tesla||New York City|United States|electrical engineering||
Thomas Edison|Milan, Ohio||United States|electrical engineering||
Michael Faraday|London||United Kingdom|physics||
James Clerk Maxwell|Edinburgh|Cambridge|United Kingdom|physics|University of Cambridge|
Ernest Rutherford||Cambridge|New Zealand|physics||Nobel Prize in Chemistry
J. J. Thomson|Manchester|Cambridge|United Kingdom|physics|University of Cambridge|Nobel Prize in Physics
William Thomson|Belfast||United Kingdom|physics|University of Glasgow|
J. Robert Oppenheimer|New York City|Princeton|United States|physics|Harvard University|
Edwin Hubble|||United States|astronomy|University of Chicago|
Carl Sagan|New York City|Seattle|United States|astronomy|University of Chicago|
Jane Goodall|London|Los Angeles|United Kingdom|primatology|University of Cambridge|
Tim Berners-Lee|London||United Kingdom|computer science|University of Oxford|Turing Award
Donald Knuth|Milwaukee||United States|computer science|California Institute of Technology|Turing Award
Geoffrey Hinton|London||United Kingdom|computer science|University of Edinburgh|Nobel Prize in Physics
Yann LeCun|||France|computer science||Turing Award
Yoshua Bengio|Paris||Canada|computer science|McGill University|Turing Award
Demis Hassabis|London||United Kingdom|artificial intelligence|University College London|Nobel Prize in Chemistry
John McCarthy|Boston||United States|computer science|Princeton University|Turing Award
Claude Shannon|||United States|mathematics|Massachusetts Institute of Technology|
Grace Hopper|New York City||United States|computer science|Yale University|
Edsger Dijkstra|Rotterdam||Netherlands|computer science|Leiden University|Turing Award
Linus Torvalds|Helsinki||Finland|computer science|University of Helsinki|
Dennis Ritchie|||United States|computer science|Harvard University|Turing Award
Ken Thompson|New Orleans||United States|computer science|University of California, Berkeley|Turing Award
""", 7)

# Politicians: name | birthplace | place of death | citizenship | party | office held | educated at
POLITICIANS = rows("""
Barack Obama|Honolulu||United States|Democratic Party|President of the United States|Harvard University
Joe Biden|Scranton||United States|Democratic Party|President of the United States|University of Delaware
Donald Trump|New York City||United States|Republican Party|President of the United States|University of Pennsylvania
George W. Bush|New Haven||United States|Republican Party|President of the United States|Yale University
George H. W. Bush||Houston|United States|Republican Party|President of the United States|Yale University
Bill Clinton|||United States|Democratic Party|President of the United States|Georgetown University
Hillary Clinton|Chicago||United States|Democratic Party|United States Secretary of State|Yale University
John F. Kennedy|Brookline|Dallas|United States|Democratic Party|President of the United States|Harvard University
Abraham Lincoln||Washington, D.C.|United States|Republican Party|President of the United States|
Franklin D. Roosevelt|||United States|Democratic Party|President of the United States|Harvard University
Theodore Roosevelt|New York City||United States|Republican Party|President of the United States|Harvard University
John Adams|||United States|Federalist Party|President of the United States|Harvard University
John Quincy Adams||Washington, D.C.|United States|Democratic-Republican Party|President of the United States|Harvard University
Kamala Harris|Oakland||United States|Democratic Party|Vice President of the United States|Howard University
Winston Churchill||London|United Kingdom|Conservative Party|Prime Minister of the United Kingdom|
Margaret Thatcher|Grantham|London|United Kingdom|Conservative Party|Prime Minister of the United Kingdom|University of Oxford
Tony Blair|Edinburgh||United Kingdom|Labour Party|Prime Minister of the United Kingdom|University of Oxford
Keir Starmer|London||United Kingdom|Labour Party|Prime Minister of the United Kingdom|University of Leeds
Boris Johnson|New York City||United Kingdom|Conservative Party|Prime Minister of the United Kingdom|University of Oxford
Rishi Sunak|Southampton||United Kingdom|Conservative Party|Prime Minister of the United Kingdom|University of Oxford
Angela Merkel|Hamburg||Germany|Christian Democratic Union|Chancellor of Germany|Leipzig University
Olaf Scholz|Osnabrück||Germany|Social Democratic Party of Germany|Chancellor of Germany|University of Hamburg
Friedrich Merz|||Germany|Christian Democratic Union|Chancellor of Germany|University of Bonn
Helmut Kohl|Ludwigshafen|Ludwigshafen|Germany|Christian Democratic Union|Chancellor of Germany|Heidelberg University
Emmanuel Macron|Amiens||France|Renaissance|President of France|Sciences Po
Charles de Gaulle|Lille||France|Union for the New Republic|President of France|
Nicolas Sarkozy|Paris||France|The Republicans|President of France|
François Mitterrand|||France|Socialist Party|President of France|
Justin Trudeau|Ottawa||Canada|Liberal Party of Canada|Prime Minister of Canada|McGill University
Pierre Trudeau|Montreal|Montreal|Canada|Liberal Party of Canada|Prime Minister of Canada|
Mark Carney|||Canada|Liberal Party of Canada|Prime Minister of Canada|Harvard University
Narendra Modi|||India|Bharatiya Janata Party|Prime Minister of India|
Jawaharlal Nehru|Prayagraj|New Delhi|India|Indian National Congress|Prime Minister of India|University of Cambridge
Indira Gandhi|Prayagraj|New Delhi|India|Indian National Congress|Prime Minister of India|
Rajiv Gandhi|Mumbai||India|Indian National Congress|Prime Minister of India|University of Cambridge
Mahatma Gandhi|Porbandar|New Delhi|India|Indian National Congress||University College London
Nelson Mandela||Johannesburg|South Africa|African National Congress|President of South Africa|
Vladimir Putin|Saint Petersburg||Russia|United Russia|President of Russia|Saint Petersburg State University
Xi Jinping|Beijing||China|Chinese Communist Party|President of China|Tsinghua University
Mao Zedong||Beijing|China|Chinese Communist Party|Chairman of the Chinese Communist Party|
Shinzo Abe|Tokyo||Japan|Liberal Democratic Party|Prime Minister of Japan|
Jacinda Ardern|Hamilton, New Zealand||New Zealand|New Zealand Labour Party|Prime Minister of New Zealand|
Luiz Inácio Lula da Silva|||Brazil|Workers' Party|President of Brazil|
Javier Milei|Buenos Aires||Argentina|La Libertad Avanza|President of Argentina|
Recep Tayyip Erdoğan|Istanbul||Turkey|Justice and Development Party|President of Turkey|
Volodymyr Zelenskyy|Kryvyi Rih||Ukraine|Servant of the People|President of Ukraine|
Giorgia Meloni|Rome||Italy|Brothers of Italy|Prime Minister of Italy|
Pedro Sánchez|Madrid||Spain|Spanish Socialist Workers' Party|Prime Minister of Spain|
Anthony Albanese|Sydney||Australia|Australian Labor Party|Prime Minister of Australia|University of Sydney
Claudia Sheinbaum|Mexico City||Mexico|Morena|President of Mexico|National Autonomous University of Mexico
""", 7)

# Business people: name | birthplace | place of death | citizenship | educated at | occupation
BUSINESS = rows("""
Bill Gates|Seattle||United States|Harvard University|entrepreneur
Steve Jobs|San Francisco||United States||entrepreneur
Steve Wozniak|San Jose||United States|University of California, Berkeley|engineer
Steve Ballmer|Detroit||United States|Harvard University|business executive
Tim Cook|Mobile||United States|Auburn University|business executive
Satya Nadella|Hyderabad||United States||business executive
Sundar Pichai|Madurai||United States|Stanford University|business executive
Larry Page|East Lansing||United States|Stanford University|entrepreneur
Sergey Brin|Moscow||United States|Stanford University|entrepreneur
Mark Zuckerberg|White Plains||United States|Harvard University|entrepreneur
Jeff Bezos|Albuquerque||United States|Princeton University|entrepreneur
Andy Jassy|||United States|Harvard University|business executive
Elon Musk|Pretoria||United States|University of Pennsylvania|entrepreneur
Jensen Huang|||United States|Stanford University|entrepreneur
Lisa Su|||United States|Massachusetts Institute of Technology|business executive
Lip-Bu Tan|Muar||United States|Massachusetts Institute of Technology|business executive
Sam Altman|Chicago||United States|Stanford University|entrepreneur
Reed Hastings|Boston||United States|Stanford University|entrepreneur
Ted Sarandos|Phoenix||United States||business executive
Larry Ellison|New York City||United States||entrepreneur
Marc Benioff|San Francisco||United States|University of Southern California|entrepreneur
Brian Chesky|||United States||entrepreneur
Travis Kalanick|Los Angeles||United States||entrepreneur
Dara Khosrowshahi|Tehran||United States||business executive
Michael Dell|Houston||United States|University of Texas at Austin|entrepreneur
Phil Knight|Portland||United States|Stanford University|entrepreneur
Elliott Hill|||United States||business executive
Brian Niccol|||United States||business executive
Walt Disney|Chicago|Burbank|United States||entrepreneur
Bob Iger|New York City||United States||business executive
Ray Kroc|Oak Park||United States||entrepreneur
Chris Kempczinski|||United States||business executive
Sam Walton|||United States||entrepreneur
Greg Abel|Edmonton||Canada|University of Alberta|business executive
Jamie Dimon|New York City||United States|Harvard University|business executive
Henry Ford|Dearborn|Dearborn|United States||industrialist
Jim Farley|||United States||business executive
William C. Durant|Boston||United States||industrialist
Mary Barra|||United States||business executive
Arvind Krishna|||United States||business executive
William Boeing|Detroit||United States||industrialist
Kelly Ortberg|||United States||business executive
Cristiano Amon|Rio de Janeiro||Brazil||business executive
John Warnock|Salt Lake City||United States||computer scientist
Shantanu Narayen|Hyderabad||United States||business executive
Daniel Ek|Stockholm||Sweden||entrepreneur
Ingvar Kamprad|||Sweden||entrepreneur
Markus Persson|Stockholm||Sweden||game designer
Oliver Blume|Braunschweig||Germany||business executive
Ola Källenius|||Sweden||business executive
Karl Benz|Karlsruhe||Germany||engineer
Ferdinand Porsche|||Germany||engineer
Werner von Siemens|||Germany||industrialist
Roland Busch|||Germany||business executive
Christian Klein|||Germany||business executive
Adolf Dassler|Herzogenaurach|Herzogenaurach|Germany||entrepreneur
Rudolf Dassler|Herzogenaurach|Herzogenaurach|Germany||entrepreneur
Bjørn Gulden|||Norway||business executive
Arthur Hoeld|||Germany||business executive
Christian Sewing|||Germany||business executive
Carsten Spohr|||Germany||business executive
Enzo Ferrari|Modena|Maranello|Italy||entrepreneur
Benedetto Vigna|||Italy||business executive
Ferruccio Lamborghini|||Italy||entrepreneur
Stephan Winkelmann|||Germany||business executive
Amancio Ortega|||Spain||entrepreneur
Óscar García Maceiras|||Spain||business executive
Bernard Arnault|Roubaix||France||business executive
Coco Chanel|Saumur|Paris|France||fashion designer
Leena Nair|||United Kingdom||business executive
Louis Renault|Paris|Paris|France||industrialist
Henri Nestlé|Frankfurt|Montreux|Switzerland||entrepreneur
Vas Narasimhan|||United States||business executive
Hans Wilsdorf|||United Kingdom||entrepreneur
Roy Jakobs|||Netherlands||business executive
Christophe Fouquet|||France||business executive
Wael Sawan|||Canada||business executive
Pascal Soriot|||France||business executive
Lee Byung-chul|||South Korea||entrepreneur
Chung Ju-yung|||South Korea||entrepreneur
Akio Morita|Nagoya|Tokyo|Japan||entrepreneur
Hiroki Totoki|||Japan||business executive
Kiichiro Toyoda|||Japan||engineer
Koji Sato|||Japan||business executive
Soichiro Honda|Hamamatsu||Japan||engineer
Toshihiro Mibe|||Japan||business executive
Fusajiro Yamauchi|Kyoto|Kyoto|Japan||entrepreneur
Shuntaro Furukawa|||Japan||business executive
Konosuke Matsushita|||Japan||entrepreneur
Masayoshi Son|||Japan|University of California, Berkeley|entrepreneur
Jack Ma|Hangzhou||China||entrepreneur
Eddie Wu|||China||business executive
Ma Huateng|||China|Shenzhen University|entrepreneur
Ren Zhengfei|||China||entrepreneur
Lei Jun|||China|Wuhan University|entrepreneur
Zhang Yiming|||China|Nankai University|entrepreneur
Liang Rubo|||China||business executive
Wang Chuanfu|||China||entrepreneur
Yang Yuanqing|||China||business executive
Jamsetji Tata|||India||industrialist
Ratan Tata|Mumbai|Mumbai|India||industrialist
Dhirubhai Ambani||Mumbai|India||entrepreneur
Mukesh Ambani|Aden||India||business executive
N. R. Narayana Murthy|||India||entrepreneur
Salil Parekh|||India||business executive
Azim Premji|Mumbai||India|Stanford University|business executive
Aliko Dangote|Kano||Nigeria||entrepreneur
Carlos Slim|Mexico City||Mexico||business executive
Amin H. Nasser|||Saudi Arabia||business executive
Tobias Lütke|||Canada||entrepreneur
Mike Lazaridis|Istanbul||Canada|University of Waterloo|entrepreneur
Mike Cannon-Brookes|||Australia|University of New South Wales|entrepreneur
Ole Kirk Christiansen|||Denmark||entrepreneur
J. C. Jacobsen|Copenhagen|Rome|Denmark||industrialist
""", 6)

# Companies: name | headquarters | founder | CEO | industry | country | year founded
COMPANIES = rows("""
Apple|Cupertino|Steve Jobs|Tim Cook|consumer electronics|United States|1976
Microsoft|Redmond|Bill Gates|Satya Nadella|software|United States|1975
Google|Mountain View|Larry Page|Sundar Pichai|internet services|United States|1998
Meta Platforms|Menlo Park|Mark Zuckerberg|Mark Zuckerberg|social media|United States|2004
Amazon|Seattle|Jeff Bezos|Andy Jassy|e-commerce|United States|1994
Tesla|Austin||Elon Musk|automotive|United States|2003
SpaceX|Starbase|Elon Musk|Elon Musk|aerospace|United States|2002
Nvidia|Santa Clara|Jensen Huang|Jensen Huang|semiconductors|United States|1993
Advanced Micro Devices|Santa Clara||Lisa Su|semiconductors|United States|1969
Intel|Santa Clara||Lip-Bu Tan|semiconductors|United States|1968
OpenAI|San Francisco|Sam Altman|Sam Altman|artificial intelligence|United States|2015
Netflix|Los Gatos|Reed Hastings|Ted Sarandos|streaming media|United States|1997
Oracle|Austin|Larry Ellison||software|United States|1977
Salesforce|San Francisco|Marc Benioff|Marc Benioff|software|United States|1999
Adobe|San Jose|John Warnock|Shantanu Narayen|software|United States|1982
Airbnb|San Francisco|Brian Chesky|Brian Chesky|hospitality|United States|2008
Uber|San Francisco|Travis Kalanick|Dara Khosrowshahi|transportation|United States|2009
Dell Technologies|Round Rock|Michael Dell|Michael Dell|computer hardware|United States|1984
IBM|Armonk||Arvind Krishna|information technology|United States|1911
Nike|Beaverton|Phil Knight|Elliott Hill|sportswear|United States|1964
Starbucks|Seattle||Brian Niccol|food and beverage|United States|1971
The Walt Disney Company|Burbank|Walt Disney|Bob Iger|entertainment|United States|1923
McDonald's|Chicago|Ray Kroc|Chris Kempczinski|fast food|United States|1940
Walmart|Bentonville|Sam Walton||retail|United States|1962
Berkshire Hathaway|Omaha||Greg Abel|conglomerate|United States|1839
JPMorgan Chase|New York City||Jamie Dimon|banking|United States|2000
Ford Motor Company|Dearborn|Henry Ford|Jim Farley|automotive|United States|1903
General Motors|Detroit|William C. Durant|Mary Barra|automotive|United States|1908
General Mills|Minneapolis|||food processing|United States|1928
Boeing|Arlington, Virginia|William Boeing|Kelly Ortberg|aerospace|United States|1916
Qualcomm|San Diego||Cristiano Amon|semiconductors|United States|1985
The Coca-Cola Company|Atlanta|||beverages|United States|1892
Spotify|Stockholm|Daniel Ek||music streaming|Sweden|2006
IKEA||Ingvar Kamprad||furniture retail|Sweden|1943
Volvo Cars|Gothenburg|||automotive|Sweden|1927
Ericsson|Stockholm|||telecommunications|Sweden|1876
Mojang Studios|Stockholm|Markus Persson||video games|Sweden|2009
Nokia|Espoo|||telecommunications|Finland|1865
Rovio Entertainment|Espoo|||video games|Finland|2003
Volkswagen|Wolfsburg||Oliver Blume|automotive|Germany|1937
Mercedes-Benz Group|Stuttgart|Karl Benz|Ola Källenius|automotive|Germany|1926
BMW|Munich|||automotive|Germany|1916
Porsche|Stuttgart|Ferdinand Porsche||automotive|Germany|1931
Siemens|Munich|Werner von Siemens|Roland Busch|industrial manufacturing|Germany|1847
SAP|Walldorf||Christian Klein|software|Germany|1972
Adidas|Herzogenaurach|Adolf Dassler|Bjørn Gulden|sportswear|Germany|1949
Puma|Herzogenaurach|Rudolf Dassler|Arthur Hoeld|sportswear|Germany|1948
Bayer|Leverkusen|||pharmaceuticals|Germany|1863
Deutsche Bank|Frankfurt||Christian Sewing|banking|Germany|1870
Lufthansa|Cologne||Carsten Spohr|aviation|Germany|1953
Ferrari|Maranello|Enzo Ferrari|Benedetto Vigna|automotive|Italy|1947
Lamborghini||Ferruccio Lamborghini|Stephan Winkelmann|automotive|Italy|1963
Fiat|Turin|||automotive|Italy|1899
Gucci|Florence|||fashion|Italy|1921
Prada|Milan|||fashion|Italy|1913
Eni|Rome|||oil and gas|Italy|1953
Inditex|Arteixo|Amancio Ortega|Óscar García Maceiras|fashion retail|Spain|1985
Telefónica|Madrid|||telecommunications|Spain|1924
Banco Santander|Santander|||banking|Spain|1857
LVMH|Paris||Bernard Arnault|luxury goods|France|1987
Chanel|London|Coco Chanel|Leena Nair|fashion|France|1910
Renault|Boulogne-Billancourt|Louis Renault||automotive|France|1899
Michelin|Clermont-Ferrand|||tyre manufacturing|France|1889
Danone|Paris|||food processing|France|1919
Nestlé|Vevey|Henri Nestlé||food processing|Switzerland|1866
Novartis|Basel||Vas Narasimhan|pharmaceuticals|Switzerland|1996
Roche|Basel|||pharmaceuticals|Switzerland|1896
Rolex|Geneva|Hans Wilsdorf||watchmaking|Switzerland|1905
Philips|Amsterdam||Roy Jakobs|electronics|Netherlands|1891
ASML|Veldhoven||Christophe Fouquet|semiconductor equipment|Netherlands|1984
Heineken|Amsterdam|||brewing|Netherlands|1864
Shell|London||Wael Sawan|oil and gas|United Kingdom|1907
BP|London|||oil and gas|United Kingdom|1909
Unilever|London|||consumer goods|United Kingdom|1929
HSBC|London|||banking|United Kingdom|1865
Vodafone|Newbury|||telecommunications|United Kingdom|1991
AstraZeneca|Cambridge||Pascal Soriot|pharmaceuticals|United Kingdom|1999
Samsung Electronics|Suwon|Lee Byung-chul||electronics|South Korea|1969
Hyundai Motor Company|Seoul|Chung Ju-yung||automotive|South Korea|1967
Hyundai Heavy Industries|Ulsan|Chung Ju-yung||shipbuilding|South Korea|1972
LG Electronics|Seoul|||electronics|South Korea|1958
Kia|Seoul|||automotive|South Korea|1944
Sony|Tokyo|Akio Morita|Hiroki Totoki|electronics|Japan|1946
Toyota Motor Corporation|Toyota|Kiichiro Toyoda|Koji Sato|automotive|Japan|1937
Honda|Tokyo|Soichiro Honda|Toshihiro Mibe|automotive|Japan|1948
Nintendo|Kyoto|Fusajiro Yamauchi|Shuntaro Furukawa|video games|Japan|1889
Panasonic|Kadoma|Konosuke Matsushita||electronics|Japan|1918
SoftBank Group|Tokyo|Masayoshi Son|Masayoshi Son|investment|Japan|1981
Mitsubishi Motors|Tokyo|||automotive|Japan|1970
Mitsubishi Electric|Tokyo|||electronics|Japan|1921
Alibaba Group|Hangzhou|Jack Ma|Eddie Wu|e-commerce|China|1999
Tencent|Shenzhen|Ma Huateng|Ma Huateng|internet services|China|1998
Huawei|Shenzhen|Ren Zhengfei||telecommunications|China|1987
Xiaomi|Beijing|Lei Jun|Lei Jun|consumer electronics|China|2010
ByteDance|Beijing|Zhang Yiming|Liang Rubo|internet services|China|2012
BYD|Shenzhen|Wang Chuanfu|Wang Chuanfu|automotive|China|1995
Lenovo|Beijing||Yang Yuanqing|computer hardware|China|1984
Tata Group|Mumbai|Jamsetji Tata||conglomerate|India|1868
Reliance Industries|Mumbai|Dhirubhai Ambani|Mukesh Ambani|conglomerate|India|
Infosys|Bangalore|N. R. Narayana Murthy|Salil Parekh|information technology|India|1981
Wipro|Bangalore|||information technology|India|1945
Dangote Group|Lagos|Aliko Dangote|Aliko Dangote|conglomerate|Nigeria|
América Movil|Mexico City|Carlos Slim||telecommunications|Mexico|2000
Petrobras|Rio de Janeiro|||oil and gas|Brazil|1953
Embraer|São José dos Campos|||aerospace|Brazil|1969
Saudi Aramco|Dhahran||Amin H. Nasser|oil and gas|Saudi Arabia|1933
Emirates|Dubai|||aviation|United Arab Emirates|1985
Qantas|Sydney|||aviation|Australia|1920
BHP|Melbourne|||mining|Australia|1885
Atlassian|Sydney|Mike Cannon-Brookes||software|Australia|2002
Shopify|Ottawa|Tobias Lütke|Tobias Lütke|e-commerce|Canada|2006
BlackBerry|Waterloo|Mike Lazaridis||telecommunications|Canada|1984
The Lego Group|Billund|Ole Kirk Christiansen||toys|Denmark|1932
Maersk|Copenhagen|||shipping|Denmark|1904
Carlsberg|Copenhagen|J. C. Jacobsen||brewing|Denmark|1847
Equinor|Stavanger|||oil and gas|Norway|1972
""", 7)

# Products: name | developer | kind of product | year introduced
PRODUCTS = rows("""
iPhone|Apple|smartphone|2007
iPad|Apple|tablet computer|2010
Macintosh|Apple|personal computer|1984
iPod|Apple|portable media player|2001
Apple Watch|Apple|smartwatch|2015
AirPods|Apple|wireless earbuds|2016
Siri|Apple|virtual assistant|2011
Windows|Microsoft|operating system|1985
Xbox|Microsoft|video game console|2001
Xbox 360|Microsoft|video game console|2005
Microsoft Excel|Microsoft|spreadsheet program|1985
Microsoft Word|Microsoft|word processor|1983
Microsoft Azure|Microsoft|cloud computing platform|2010
Kinect|Microsoft|motion sensing device|2010
Android|Google|operating system|2008
Google Chrome|Google|web browser|2008
Gmail|Google|email service|2004
Google Maps|Google|web mapping service|2005
Google Pixel|Google|smartphone|2016
Kindle|Amazon|e-reader|2007
Alexa|Amazon|virtual assistant|2014
Amazon Web Services|Amazon|cloud computing platform|2006
ChatGPT|OpenAI|chatbot|2022
Facebook|Meta Platforms|social network|2004
Meta Quest|Meta Platforms|virtual reality headset|2019
PlayStation|Sony|video game console|1994
PlayStation 5|Sony|video game console|2020
Walkman|Sony|portable media player|1979
Trinitron|Sony|television technology|1968
Nintendo Switch|Nintendo|video game console|2017
Nintendo 64|Nintendo|video game console|1996
Wii|Nintendo|video game console|2006
Game Boy|Nintendo|handheld game console|1989
Super Mario Bros.|Nintendo|video game|1985
The Legend of Zelda|Nintendo|video game|1986
Minecraft|Mojang Studios|video game|2011
Angry Birds|Rovio Entertainment|video game|2009
Samsung Galaxy S|Samsung Electronics|smartphone|2010
Tesla Model S|Tesla|electric car|2012
Tesla Model 3|Tesla|electric car|2017
Falcon 9|SpaceX|rocket|2010
Starlink|SpaceX|satellite internet service|2019
Toyota Prius|Toyota Motor Corporation|hybrid car|1997
Toyota Corolla|Toyota Motor Corporation|compact car|1966
Honda Civic|Honda|compact car|1972
Volkswagen Golf|Volkswagen|compact car|1974
Volkswagen Beetle|Volkswagen|compact car|1938
Porsche 911|Porsche|sports car|1964
Ford Mustang|Ford Motor Company|sports car|1964
Ford Model T|Ford Motor Company|automobile|1908
Boeing 747|Boeing|airliner|1969
Boeing 737|Boeing|airliner|1967
Embraer E190|Embraer|airliner|2004
GeForce|Nvidia|graphics processing unit|1999
CUDA|Nvidia|parallel computing platform|2007
Ryzen|Advanced Micro Devices|microprocessor|2017
Pentium|Intel|microprocessor|1993
Snapdragon|Qualcomm|system on a chip|2007
Oracle Database|Oracle|database management system|1979
SAP S/4HANA|SAP|enterprise software|2015
Photoshop|Adobe|image editing software|1990
Adobe Acrobat|Adobe|document software|1993
WeChat|Tencent|messaging app|2011
TikTok|ByteDance|video-sharing app|2016
Douyin|ByteDance|video-sharing app|2016
Taobao|Alibaba Group|online marketplace|2003
HarmonyOS|Huawei|operating system|2019
Nokia 3310|Nokia|mobile phone|2000
ThinkPad|IBM|laptop|1992
IBM Watson|IBM|question-answering system|2010
""", 4)

# Sports teams: name | home city | league | sport | home venue
TEAMS = rows("""
Real Madrid|Madrid|La Liga|football|Estadio Santiago Bernabéu
Atlético Madrid|Madrid|La Liga|football|Metropolitano Stadium
FC Barcelona|Barcelona|La Liga|football|Spotify Camp Nou
Real Sociedad|San Sebastián|La Liga|football|Anoeta Stadium
Sevilla FC|Seville|La Liga|football|Ramón Sánchez Pizjuán Stadium
Real Betis|Seville|La Liga|football|Benito Villamarín Stadium
Valencia CF|Valencia|La Liga|football|Mestalla Stadium
Athletic Bilbao|Bilbao|La Liga|football|San Mamés Stadium
Villarreal CF|Villarreal|La Liga|football|Estadio de la Cerámica
Manchester United|Manchester|Premier League|football|Old Trafford
Manchester City|Manchester|Premier League|football|Etihad Stadium
Liverpool FC|Liverpool|Premier League|football|Anfield
Everton|Liverpool|Premier League|football|Hill Dickinson Stadium
Arsenal|London|Premier League|football|Emirates Stadium
Chelsea|London|Premier League|football|Stamford Bridge
Tottenham Hotspur|London|Premier League|football|Tottenham Hotspur Stadium
Aston Villa|Birmingham|Premier League|football|Villa Park
Newcastle United|Newcastle upon Tyne|Premier League|football|St James' Park
Brighton & Hove Albion|Brighton|Premier League|football|Falmer Stadium
Sunderland AFC|Sunderland|Premier League|football|Stadium of Light
Celtic|Glasgow|Scottish Premiership|football|Celtic Park
Rangers|Glasgow|Scottish Premiership|football|Ibrox Stadium
Bayern Munich|Munich|Bundesliga|football|Allianz Arena
Borussia Dortmund|Dortmund|Bundesliga|football|Westfalenstadion
Borussia Mönchengladbach|Mönchengladbach|Bundesliga|football|Borussia-Park
Bayer Leverkusen|Leverkusen|Bundesliga|football|BayArena
VfL Wolfsburg|Wolfsburg|Bundesliga|football|Volkswagen Arena
RB Leipzig|Leipzig|Bundesliga|football|Red Bull Arena
Schalke 04|Gelsenkirchen|2. Bundesliga|football|Veltins-Arena
Juventus|Turin|Serie A|football|Allianz Stadium
Inter Milan|Milan|Serie A|football|San Siro
AC Milan|Milan|Serie A|football|San Siro
Napoli|Naples|Serie A|football|Stadio Diego Armando Maradona
AS Roma|Rome|Serie A|football|Stadio Olimpico
Lazio|Rome|Serie A|football|Stadio Olimpico
Bologna FC|Bologna|Serie A|football|Stadio Renato Dall'Ara
Paris Saint-Germain|Paris|Ligue 1|football|Parc des Princes
Olympique de Marseille|Marseille|Ligue 1|football|Stade Vélodrome
Olympique Lyonnais|Lyon|Ligue 1|football|Groupama Stadium
AFC Ajax|Amsterdam|Eredivisie|football|Johan Cruyff Arena
PSV Eindhoven|Eindhoven|Eredivisie|football|Philips Stadion
Feyenoord|Rotterdam|Eredivisie|football|De Kuip
SL Benfica|Lisbon|Primeira Liga|football|Estádio da Luz
FC Porto|Porto|Primeira Liga|football|Estádio do Dragão
Sporting CP|Lisbon|Primeira Liga|football|Estádio José Alvalade
Galatasaray|Istanbul|Süper Lig|football|Rams Park
Fenerbahçe|Istanbul|Süper Lig|football|Şükrü Saracoğlu Stadium
Al Nassr|Riyadh|Saudi Pro League|football|Al-Awwal Park
Al-Hilal|Riyadh|Saudi Pro League|football|Kingdom Arena
Al-Ittihad|Jeddah|Saudi Pro League|football|King Abdullah Sports City
Al-Ahli Saudi|Jeddah|Saudi Pro League|football|
Inter Miami|Miami|Major League Soccer|football|Chase Stadium
Los Angeles FC|Los Angeles|Major League Soccer|football|BMO Stadium
LA Galaxy|Carson|Major League Soccer|football|Dignity Health Sports Park
Vancouver Whitecaps|Vancouver|Major League Soccer|football|BC Place
Toronto FC|Toronto|Major League Soccer|football|BMO Field
Boca Juniors|Buenos Aires|Argentine Primera División|football|La Bombonera
River Plate|Buenos Aires|Argentine Primera División|football|Estadio Monumental
Rosario Central|Rosario|Argentine Primera División|football|Gigante de Arroyito
Santos FC|Santos|Campeonato Brasileiro Série A|football|Vila Belmiro
Corinthians|São Paulo|Campeonato Brasileiro Série A|football|Neo Química Arena
Flamengo|Rio de Janeiro|Campeonato Brasileiro Série A|football|Maracanã Stadium
Fluminense|Rio de Janeiro|Campeonato Brasileiro Série A|football|Maracanã Stadium
Club León|León|Liga MX|football|Estadio León
Club América|Mexico City|Liga MX|football|Estadio Azteca
Los Angeles Lakers|Los Angeles|National Basketball Association|basketball|Crypto.com Arena
Los Angeles Clippers|Inglewood|National Basketball Association|basketball|Intuit Dome
Golden State Warriors|San Francisco|National Basketball Association|basketball|Chase Center
Houston Rockets|Houston|National Basketball Association|basketball|Toyota Center
Milwaukee Bucks|Milwaukee|National Basketball Association|basketball|Fiserv Forum
Denver Nuggets|Denver|National Basketball Association|basketball|Ball Arena
Philadelphia 76ers|Philadelphia|National Basketball Association|basketball|
Boston Celtics|Boston|National Basketball Association|basketball|TD Garden
Oklahoma City Thunder|Oklahoma City|National Basketball Association|basketball|Paycom Center
San Antonio Spurs|San Antonio|National Basketball Association|basketball|Frost Bank Center
Dallas Mavericks|Dallas|National Basketball Association|basketball|American Airlines Center
Portland Trail Blazers|Portland|National Basketball Association|basketball|Moda Center
Phoenix Suns|Phoenix|National Basketball Association|basketball|
Memphis Grizzlies|Memphis|National Basketball Association|basketball|FedExForum
New Orleans Pelicans|New Orleans|National Basketball Association|basketball|Smoothie King Center
Minnesota Timberwolves|Minneapolis|National Basketball Association|basketball|Target Center
Cleveland Cavaliers|Cleveland|National Basketball Association|basketball|Rocket Arena
Atlanta Hawks|Atlanta|National Basketball Association|basketball|State Farm Arena
New York Knicks|New York City|National Basketball Association|basketball|Madison Square Garden
Brooklyn Nets|New York City|National Basketball Association|basketball|Barclays Center
Sacramento Kings|Sacramento|National Basketball Association|basketball|Golden 1 Center
Indiana Pacers|Indianapolis|National Basketball Association|basketball|Gainbridge Fieldhouse
Utah Jazz|Salt Lake City|National Basketball Association|basketball|Delta Center
Orlando Magic|Orlando|National Basketball Association|basketball|Kia Center
Miami Heat|Miami|National Basketball Association|basketball|Kaseya Center
Chicago Bulls|Chicago|National Basketball Association|basketball|United Center
Toronto Raptors|Toronto|National Basketball Association|basketball|Scotiabank Arena
Detroit Pistons|Detroit|National Basketball Association|basketball|Little Caesars Arena
Los Angeles Dodgers|Los Angeles|Major League Baseball|baseball|Dodger Stadium
Los Angeles Angels|Anaheim|Major League Baseball|baseball|Angel Stadium
New York Yankees|New York City|Major League Baseball|baseball|Yankee Stadium
New York Mets|New York City|Major League Baseball|baseball|Citi Field
Atlanta Braves|Atlanta|Major League Baseball|baseball|Truist Park
Toronto Blue Jays|Toronto|Major League Baseball|baseball|Rogers Centre
San Diego Padres|San Diego|Major League Baseball|baseball|Petco Park
Philadelphia Phillies|Philadelphia|Major League Baseball|baseball|Citizens Bank Park
Houston Astros|Houston|Major League Baseball|baseball|Daikin Park
Boston Red Sox|Boston|Major League Baseball|baseball|Fenway Park
Chicago Cubs|Chicago|Major League Baseball|baseball|Wrigley Field
Kansas City Chiefs|Kansas City|National Football League|American football|Arrowhead Stadium
Buffalo Bills|Buffalo|National Football League|American football|Highmark Stadium
Baltimore Ravens|Baltimore|National Football League|American football|M&T Bank Stadium
Cincinnati Bengals|Cincinnati|National Football League|American football|Paycor Stadium
Philadelphia Eagles|Philadelphia|National Football League|American football|Lincoln Financial Field
Minnesota Vikings|Minneapolis|National Football League|American football|U.S. Bank Stadium
Pittsburgh Steelers|Pittsburgh|National Football League|American football|Acrisure Stadium
San Francisco 49ers|Santa Clara|National Football League|American football|Levi's Stadium
Miami Dolphins|Miami|National Football League|American football|Hard Rock Stadium
Green Bay Packers|Green Bay|National Football League|American football|Lambeau Field
Dallas Cowboys|Arlington, Texas|National Football League|American football|AT&T Stadium
Edmonton Oilers|Edmonton|National Hockey League|ice hockey|Rogers Place
Pittsburgh Penguins|Pittsburgh|National Hockey League|ice hockey|PPG Paints Arena
Washington Capitals|Washington, D.C.|National Hockey League|ice hockey|Capital One Arena
Toronto Maple Leafs|Toronto|National Hockey League|ice hockey|Scotiabank Arena
Colorado Avalanche|Denver|National Hockey League|ice hockey|Ball Arena
Tampa Bay Lightning|Tampa|National Hockey League|ice hockey|
New York Rangers|New York City|National Hockey League|ice hockey|Madison Square Garden
Vegas Golden Knights|Las Vegas|National Hockey League|ice hockey|T-Mobile Arena
Minnesota Wild|Saint Paul|National Hockey League|ice hockey|Xcel Energy Center
Boston Bruins|Boston|National Hockey League|ice hockey|TD Garden
Montreal Canadiens|Montreal|National Hockey League|ice hockey|Bell Centre
Royal Challengers Bengaluru|Bangalore|Indian Premier League|cricket|M. Chinnaswamy Stadium
Mumbai Indians|Mumbai|Indian Premier League|cricket|Wankhede Stadium
Chennai Super Kings|Chennai|Indian Premier League|cricket|M. A. Chidambaram Stadium
Sunrisers Hyderabad|Hyderabad|Indian Premier League|cricket|Rajiv Gandhi International Cricket Stadium
Gujarat Titans|Ahmedabad|Indian Premier League|cricket|Narendra Modi Stadium
Peshawar Zalmi|Peshawar|Pakistan Super League|cricket|
Lahore Qalandars|Lahore|Pakistan Super League|cricket|Gaddafi Stadium
Yorkshire County Cricket Club|Leeds|County Championship|cricket|Headingley
Durham County Cricket Club|Durham|County Championship|cricket|Riverside Ground
Red Bull Racing|Milton Keynes|Formula One|motor racing|
Scuderia Ferrari|Maranello|Formula One|motor racing|
McLaren|Woking|Formula One|motor racing|
Mercedes-AMG Petronas F1 Team|Brackley|Formula One|motor racing|
Aston Martin Aramco F1 Team|Silverstone|Formula One|motor racing|
Williams Racing|Grove|Formula One|motor racing|
""", 5)

# Universities: name | city | year founded
UNIVERSITIES = rows("""
Harvard University|Cambridge, Massachusetts|1636
Massachusetts Institute of Technology|Cambridge, Massachusetts|1861
Stanford University|Stanford|1885
Yale University|New Haven|1701
Princeton University|Princeton|1746
Columbia University|New York City|1754
University of Chicago|Chicago|1890
University of Pennsylvania|Philadelphia|1740
Cornell University|Ithaca|1865
University of California, Berkeley|Berkeley|1868
California Institute of Technology|Pasadena|1891
Howard University|Washington, D.C.|1867
Georgetown University|Washington, D.C.|1789
Northwestern University|Evanston|1851
University of Michigan|Ann Arbor|1817
University of Southern California|Los Angeles|1880
University of Texas at Austin|Austin|1883
University of Maine|Orono|1865
University of Delaware|Newark, Delaware|1743
Auburn University|Auburn|1856
University of Washington|Seattle|1861
Washington University in St. Louis|St. Louis|1853
Oregon State University|Corvallis|1868
University of Oxford|Oxford|1096
University of Cambridge|Cambridge|1209
University of Edinburgh|Edinburgh|1583
University of Glasgow|Glasgow|1451
University College London|London|1826
King's College London|London|1829
Imperial College London|London|1907
University of Leeds|Leeds|1904
University of Exeter|Exeter|1955
University of Kent|Canterbury|1965
Queen's University Belfast|Belfast|1845
Trinity College Dublin|Dublin|1592
University College Dublin|Dublin|1854
University of Paris|Paris|1150
Sciences Po|Paris|1872
École normale supérieure|Paris|1794
Ludwig Maximilian University of Munich|Munich|1472
Heidelberg University|Heidelberg|1386
University of Göttingen|Göttingen|1734
University of Hamburg|Hamburg|1919
University of Bonn|Bonn|1818
Leipzig University|Leipzig|1409
University of Tübingen|Tübingen|1477
ETH Zurich|Zurich|1855
University of Basel|Basel|1460
University of Vienna|Vienna|1365
University of Copenhagen|Copenhagen|1479
University of Helsinki|Helsinki|1640
Uppsala University|Uppsala|1477
Leiden University|Leiden|1575
Jagiellonian University|Kraków|1364
University of Pisa|Pisa|1343
University of Turin|Turin|1404
University of Bologna|Bologna|1088
University of Salamanca|Salamanca|1218
Saint Petersburg State University|Saint Petersburg|1724
University of Tokyo|Tokyo|1877
Waseda University|Tokyo|1882
Kyoto University|Kyoto|1897
Tsinghua University|Beijing|1911
Peking University|Beijing|1898
Shenzhen University|Shenzhen|1983
Wuhan University|Wuhan|1893
Nankai University|Tianjin|1919
Seoul National University|Seoul|1946
University of Toronto|Toronto|1827
McGill University|Montreal|1821
University of Alberta|Edmonton|1908
University of Waterloo|Waterloo|1957
University of Sydney|Sydney|1850
University of Melbourne|Melbourne|1853
University of New South Wales|Sydney|1949
National Autonomous University of Mexico|Mexico City|1910
National University of San Marcos|Lima|1551
University of Ibadan|Ibadan|1948
Cairo University|Cairo|1908
University of Cape Town|Cape Town|1829
Indian Institute of Technology Bombay|Mumbai|1958
""", 3)

# Film directors: name | birthplace | place of death | citizenship
DIRECTORS = rows("""
Steven Spielberg|Cincinnati||United States
Martin Scorsese|New York City||United States
Christopher Nolan|London||United Kingdom
Quentin Tarantino|Knoxville||United States
Stanley Kubrick|New York City||United States
Alfred Hitchcock|London|Los Angeles|United Kingdom
Francis Ford Coppola|Detroit||United States
Sofia Coppola|New York City||United States
Akira Kurosawa|Tokyo|Tokyo|Japan
Hayao Miyazaki|Tokyo||Japan
Federico Fellini|Rimini|Rome|Italy
Ingmar Bergman|Uppsala||Sweden
Pedro Almodóvar|||Spain
Bong Joon-ho|Daegu||South Korea
Park Chan-wook|Seoul||South Korea
Satyajit Ray|Kolkata|Kolkata|India
Guillermo del Toro|Guadalajara||Mexico
Alfonso Cuarón|Mexico City||Mexico
Alejandro González Iñárritu|Mexico City||Mexico
James Cameron|||Canada
Denis Villeneuve|||Canada
Peter Jackson|||New Zealand
Ridley Scott|South Shields||United Kingdom
Wong Kar-wai|Shanghai||China
Zhang Yimou|Xi'an||China
Jean-Luc Godard|Paris||France
François Truffaut|Paris||France
Luc Besson|Paris||France
Fritz Lang|Vienna|Los Angeles|Austria
Wim Wenders|Düsseldorf||Germany
Sergei Eisenstein|Riga|Moscow|Russia
Andrei Tarkovsky||Paris|Russia
Michael Haneke|Munich||Austria
Greta Gerwig|Sacramento||United States
Joel Coen|Minneapolis||United States
Kathryn Bigelow|||United States
Spike Lee|Atlanta||United States
George Lucas|Modesto||United States
Sergio Leone|Rome|Rome|Italy
Roberto Benigni|||Italy
Vittorio De Sica||Paris|Italy
""", 4)

# Films: title | director | original language | year released
FILMS = rows("""
Jaws|Steven Spielberg|English|1975
E.T. the Extra-Terrestrial|Steven Spielberg|English|1982
Schindler's List|Steven Spielberg|English|1993
Jurassic Park|Steven Spielberg|English|1993
Saving Private Ryan|Steven Spielberg|English|1998
Taxi Driver|Martin Scorsese|English|1976
Goodfellas|Martin Scorsese|English|1990
The Departed|Martin Scorsese|English|2006
The Irishman|Martin Scorsese|English|2019
Inception|Christopher Nolan|English|2010
Oppenheimer|Christopher Nolan|English|2023
The Dark Knight|Christopher Nolan|English|2008
Interstellar|Christopher Nolan|English|2014
Memento|Christopher Nolan|English|2000
Pulp Fiction|Quentin Tarantino|English|1994
Kill Bill: Volume 1|Quentin Tarantino|English|2003
Django Unchained|Quentin Tarantino|English|2012
2001: A Space Odyssey|Stanley Kubrick|English|1968
The Shining (film)|Stanley Kubrick|English|1980
A Clockwork Orange|Stanley Kubrick|English|1971
Dr. Strangelove|Stanley Kubrick|English|1964
Psycho|Alfred Hitchcock|English|1960
Vertigo|Alfred Hitchcock|English|1958
The Birds|Alfred Hitchcock|English|1963
Rear Window|Alfred Hitchcock|English|1954
The Godfather|Francis Ford Coppola|English|1972
Apocalypse Now|Francis Ford Coppola|English|1979
Lost in Translation|Sofia Coppola|English|2003
Marie Antoinette|Sofia Coppola|English|2006
Seven Samurai|Akira Kurosawa|Japanese|1954
Rashomon|Akira Kurosawa|Japanese|1950
Ran|Akira Kurosawa|Japanese|1985
Spirited Away|Hayao Miyazaki|Japanese|2001
My Neighbor Totoro|Hayao Miyazaki|Japanese|1988
Princess Mononoke|Hayao Miyazaki|Japanese|1997
La Dolce Vita|Federico Fellini|Italian|1960
8½|Federico Fellini|Italian|1963
The Seventh Seal|Ingmar Bergman|Swedish|1957
Persona|Ingmar Bergman|Swedish|1966
All About My Mother|Pedro Almodóvar|Spanish|1999
Talk to Her|Pedro Almodóvar|Spanish|2002
Parasite|Bong Joon-ho|Korean|2019
Memories of Murder|Bong Joon-ho|Korean|2003
Snowpiercer|Bong Joon-ho|English|2013
Oldboy|Park Chan-wook|Korean|2003
The Handmaiden|Park Chan-wook|Korean|2016
Pather Panchali|Satyajit Ray|Bengali|1955
Pan's Labyrinth|Guillermo del Toro|Spanish|2006
The Shape of Water|Guillermo del Toro|English|2017
Roma|Alfonso Cuarón|Spanish|2018
Gravity|Alfonso Cuarón|English|2013
Birdman|Alejandro González Iñárritu|English|2014
The Revenant|Alejandro González Iñárritu|English|2015
Amores perros|Alejandro González Iñárritu|Spanish|2000
Titanic|James Cameron|English|1997
Avatar|James Cameron|English|2009
The Terminator|James Cameron|English|1984
Dune|Denis Villeneuve|English|2021
Arrival|Denis Villeneuve|English|2016
Blade Runner 2049|Denis Villeneuve|English|2017
The Lord of the Rings: The Fellowship of the Ring|Peter Jackson|English|2001
King Kong|Peter Jackson|English|2005
Alien|Ridley Scott|English|1979
Blade Runner|Ridley Scott|English|1982
Gladiator|Ridley Scott|English|2000
In the Mood for Love|Wong Kar-wai|Cantonese|2000
Chungking Express|Wong Kar-wai|Cantonese|1994
Raise the Red Lantern|Zhang Yimou|Mandarin Chinese|1991
Hero|Zhang Yimou|Mandarin Chinese|2002
Breathless|Jean-Luc Godard|French|1960
Contempt|Jean-Luc Godard|French|1963
The 400 Blows|François Truffaut|French|1959
Léon: The Professional|Luc Besson|English|1994
The Fifth Element|Luc Besson|English|1997
Metropolis|Fritz Lang|German|1927
Wings of Desire|Wim Wenders|German|1987
Paris, Texas|Wim Wenders|English|1984
Battleship Potemkin|Sergei Eisenstein|Russian|1925
Solaris|Andrei Tarkovsky|Russian|1972
Stalker|Andrei Tarkovsky|Russian|1979
The White Ribbon|Michael Haneke|German|2009
Amour|Michael Haneke|French|2012
Lady Bird|Greta Gerwig|English|2017
Barbie|Greta Gerwig|English|2023
Little Women|Greta Gerwig|English|2019
Fargo|Joel Coen|English|1996
The Big Lebowski|Joel Coen|English|1998
The Hurt Locker|Kathryn Bigelow|English|2008
Zero Dark Thirty|Kathryn Bigelow|English|2012
Do the Right Thing|Spike Lee|English|1989
Malcolm X|Spike Lee|English|1992
Star Wars|George Lucas|English|1977
American Graffiti|George Lucas|English|1973
The Good, the Bad and the Ugly|Sergio Leone|Italian|1966
Once Upon a Time in the West|Sergio Leone|Italian|1968
Life Is Beautiful|Roberto Benigni|Italian|1997
Bicycle Thieves|Vittorio De Sica|Italian|1948
""", 4)

# Religious founders: name | birthplace | place of death | citizenship
FOUNDERS = rows("""
Gautama Buddha|Lumbini|Kushinagar|
Muhammad|Mecca|Medina|
Guru Nanak|Nankana Sahib|Kartarpur|
Confucius|Qufu|Qufu|
Martin Luther|Eisleben|Eisleben|Germany
John Wesley|Epworth|London|United Kingdom
Joseph Smith|||United States
Bahá'u'lláh|Tehran|Acre|
""", 4)

# Religions: name | founder | place of origin | scripture
RELIGIONS = rows("""
Buddhism|Gautama Buddha|Bodh Gaya|Tripitaka
Islam|Muhammad|Mecca|Quran
Christianity||Jerusalem|Bible
Judaism|||Torah
Hinduism|||Vedas
Sikhism|Guru Nanak||Guru Granth Sahib
Jainism|||Agamas
Confucianism|Confucius|Qufu|Analects
Taoism|||Tao Te Ching
Lutheranism|Martin Luther|Wittenberg|
Methodism|John Wesley|Oxford|
The Church of Jesus Christ of Latter-day Saints|Joseph Smith|Fayette, New York|Book of Mormon
Bahá'í Faith|Bahá'u'lláh|Baghdad|Kitáb-i-Aqdas
Shinto|||Kojiki
Zoroastrianism|||Avesta
""", 4)

# Languages: name | family | writing system
LANGUAGES = rows("""
English|Indo-European|Latin script
French|Indo-European|Latin script
German|Indo-European|Latin script
Spanish|Indo-European|Latin script
Portuguese|Indo-European|Latin script
Italian|Indo-European|Latin script
Dutch|Indo-European|Latin script
Swedish|Indo-European|Latin script
Norwegian|Indo-European|Latin script
Danish|Indo-European|Latin script
Icelandic|Indo-European|Latin script
Irish|Indo-European|Latin script
Polish|Indo-European|Latin script
Czech|Indo-European|Latin script
Slovak|Indo-European|Latin script
Slovene|Indo-European|Latin script
Croatian|Indo-European|Latin script
Bosnian|Indo-European|Latin script
Montenegrin|Indo-European|Latin script
Serbian|Indo-European|Cyrillic script
Macedonian|Indo-European|Cyrillic script
Bulgarian|Indo-European|Cyrillic script
Russian|Indo-European|Cyrillic script
Ukrainian|Indo-European|Cyrillic script
Belarusian|Indo-European|Cyrillic script
Romanian|Indo-European|Latin script
Lithuanian|Indo-European|Latin script
Latvian|Indo-European|Latin script
Albanian|Indo-European|Latin script
Greek|Indo-European|Greek alphabet
Armenian|Indo-European|Armenian alphabet
Persian|Indo-European|Perso-Arabic script
Pashto|Indo-European|Perso-Arabic script
Urdu|Indo-European|Perso-Arabic script
Hindi|Indo-European|Devanagari script
Nepali|Indo-European|Devanagari script
Bengali|Indo-European|Bengali script
Sinhala|Indo-European|Sinhala script
Finnish|Uralic|Latin script
Estonian|Uralic|Latin script
Hungarian|Uralic|Latin script
Turkish|Turkic|Latin script
Kazakh|Turkic|Cyrillic script
Uzbek|Turkic|Latin script
Arabic|Afroasiatic|Arabic script
Hebrew|Afroasiatic|Hebrew alphabet
Amharic|Afroasiatic|Ge'ez script
Maltese|Afroasiatic|Latin script
Swahili|Niger-Congo|Latin script
Kinyarwanda|Niger-Congo|Latin script
Gikuyu|Niger-Congo|Latin script
Mandarin Chinese|Sino-Tibetan|Chinese characters
Cantonese|Sino-Tibetan|Chinese characters
Burmese|Sino-Tibetan|Burmese script
Japanese|Japonic|kanji and kana
Korean|Koreanic|Hangul alphabet
Vietnamese|Austroasiatic|Latin script
Khmer|Austroasiatic|Khmer script
Thai|Kra-Dai|Thai script
Lao|Kra-Dai|Lao script
Malay|Austronesian|Latin script
Indonesian|Austronesian|Latin script
Filipino|Austronesian|Latin script
Malagasy|Austronesian|Latin script
Mongolian|Mongolic|Cyrillic script
Georgian|Kartvelian|Georgian script
Tamil|Dravidian|Tamil script
Telugu|Dravidian|Telugu script
Kannada|Dravidian|Kannada script
Basque||Latin script
""", 3)

# ===== END OF DATA =====

# ---------------------------------------------------------------------------
# Relation templates (fact wording). {s}=subject, {o}=value,
# {a_o}="a/an value", {o_the}=value with "the" where natural.
# A fact and its later updates reuse the same template index.
# ---------------------------------------------------------------------------
TEMPLATES = {
    'born_in': ["{s} was born in the city of {o}.", "{s} was born in {o}."],
    'died_in': ["{s} died in {o}.", "{s} passed away in the city of {o}."],
    'citizen_of': ["{s} is a citizen of {o}.", "{s} holds the citizenship of {o}."],
    'native_language': ["{s} speaks {o}.", "The native language of {s} is {o}."],
    'sport': ["{s} competes in the sport of {o}."],
    'position': ["{s} plays the position of {o}.", "{s} plays as {a_o}."],
    'plays_for': ["{s} plays for {o}.", "{s} is a member of the {o} squad."],
    'races_for': ["{s} drives for {o}.", "{s} races for the {o} team."],
    'occupation': ["{s} is known as {a_o}.", "By profession, {s} is {a_o}."],
    'field': ["{s} works in the field of {o}.", "{s} is a researcher in {o}."],
    'educated_at': ["{s} was educated at {o}.", "{s} studied at {o}."],
    'award': ["{s} received the {o}.", "{s} was awarded the {o}."],
    'genre': ["{s} plays {o} music.", "The musical genre of {s} is {o}."],
    'instrument': ["{s} plays the {o}."],
    'member_of': ["{s} is a member of the band {o}.", "{s} belongs to the musical group {o}."],
    'party': ["{s} is a member of {o_the}.", "{s} is affiliated with {o_the}."],
    'position_held': ["{s} held the position of {o}.", "{s} served as {o}."],
    'capital': ["The capital of {s} is {o}.", "{o} is the capital of {s}."],
    'official_language': ["The official language of {s} is {o}.", "{o} is the official language of {s}."],
    'currency': ["The currency of {s} is the {o}.", "{s} uses the {o} as its currency."],
    'continent': ["{s} is located in the continent of {o}.", "{s} is a country in {o}."],
    'city_country': ["{s} is a city in {o}.", "{s} is located in the country of {o}."],
    'hq': ["{s} is headquartered in {o}.", "The headquarters of {s} are located in {o}."],
    'founded_by': ["{s} was founded by {o}.", "{o} is the founder of {s}."],
    'ceo': ["The chief executive officer of {s} is {o}.", "{o} is the CEO of {s}."],
    'industry': ["{s} operates in the {o} industry.", "{s} is a company in the {o} sector."],
    'company_country': ["{s} is a company from {o}.", "{s} was founded in the country of {o}."],
    'company_year': ["{s} was founded in {o}.", "{s} was established in the year {o}."],
    'author': ["{s} was written by {o}.", "{o} wrote {s}.", "{o} is the author of {s}."],
    'book_language': ["{s} was originally written in {o}.", "The original language of {s} is {o}."],
    'book_year': ["{s} was first published in {o}.", "{s} was published in the year {o}."],
    'director': ["{s} was directed by {o}.", "{o} directed {s}."],
    'film_language': ["The film {s} is in {o}.", "The original language of the film {s} is {o}."],
    'film_year': ["The film {s} was released in {o}.", "{s} premiered in {o}."],
    'team_city': ["{s} is based in {o}.", "The home city of {s} is {o}."],
    'league': ["{s} competes in {o_the}.", "{s} plays its league matches in {o_the}."],
    'stadium': ["The home ground of {s} is {o}.", "{s} plays its home games at {o}."],
    'team_sport': ["{s} is a professional {o} team."],
    'formed_in': ["{s} was formed in {o}.", "The band {s} was founded in {o}."],
    'band_country': ["{s} is a band from {o}.", "{s} originates from {o}."],
    'developer': ["{s} was developed by {o}.", "{s} is a product of {o}."],
    'product_type': ["{s} is {a_o}.", "{s} is a type of {o}."],
    'product_year': ["{s} was introduced in {o}.", "{s} was first released in {o}."],
    'uni_city': ["{s} is located in {o}.", "{s} is a university in the city of {o}."],
    'uni_year': ["{s} was founded in {o}.", "{s} was established in {o}."],
    'lang_family': ["{s} belongs to the {o} language family.", "{s} is a member of the {o} family of languages."],
    'script': ["{s} is written in {o_the}.", "{s} is written using {o_the}."],
    'origin': ["{s} originated in {o}.", "{s} first emerged in {o}."],
    'scripture': ["The holy scripture of {s} is the {o}.", "The central religious text of {s} is the {o}."],
}

# Single-hop question wording (never the fact sentence itself).
QUESTIONS = {
    'born_in': ["Where was {s} born?", "What is the birthplace of {s}?"],
    'died_in': ["Where did {s} die?", "What was the place of death of {s}?"],
    'citizen_of': ["What is the nationality of {s}?", "Which country is {s} a national of?"],
    'native_language': ["What is the mother tongue of {s}?", "Which language does {s} speak natively?"],
    'position': ["What position does {s} play?", "In which role does {s} line up on the field?"],
    'plays_for': ["Which team is {s} on?", "For which club does {s} currently play?"],
    'races_for': ["Which Formula One team is {s} with?", "For which constructor does {s} race?"],
    'occupation': ["What is the profession of {s}?", "What does {s} do for a living?"],
    'field': ["What is the research area of {s}?", "In which discipline is {s} known?"],
    'educated_at': ["Which university did {s} attend?", "Where did {s} go to university?"],
    'award': ["Which prize was {s} given?", "What major award did {s} win?"],
    'genre': ["What genre of music is {s} associated with?", "What style of music does {s} make?"],
    'instrument': ["What instrument does {s} play?", "Which instrument is {s} known for playing?"],
    'member_of': ["Which band is {s} part of?", "In which group does {s} perform?"],
    'party': ["Which political party does {s} belong to?", "What party is {s} affiliated with?"],
    'position_held': ["What office did {s} hold?", "Which political post has {s} occupied?"],
    'capital': ["What is the capital city of {s}?", "Which city serves as the capital of {s}?"],
    'official_language': ["What language is official in {s}?", "Which language has official status in {s}?"],
    'currency': ["What currency is used in {s}?", "What is the money of {s} called?"],
    'continent': ["On which continent is {s}?", "Which continent does {s} belong to?"],
    'city_country': ["Which country is {s} in?", "In what country can {s} be found?"],
    'hq': ["Where is the head office of {s}?", "In which city does {s} have its headquarters?"],
    'founded_by': ["Who founded {s}?", "Who established {s}?"],
    'ceo': ["Who is the current CEO of {s}?", "Who runs {s} as chief executive?"],
    'industry': ["What industry is {s} in?", "What line of business is {s} in?"],
    'company_country': ["Which country does the company {s} come from?", "What is the home country of {s}?"],
    'company_year': ["In what year was {s} founded?", "When was the company {s} established?"],
    'author': ["Who is the author of {s}?", "Who wrote the work {s}?"],
    'book_language': ["What was the original language of {s}?", "In what language was {s} first written?"],
    'book_year': ["When was {s} first published?", "In what year did {s} first appear in print?"],
    'director': ["Who was the director of the film {s}?", "Who directed the movie {s}?"],
    'film_language': ["In what language was the film {s} made?", "What is the language of the movie {s}?"],
    'film_year': ["In which year was the film {s} released?", "When did the movie {s} come out?"],
    'team_city': ["Which city is home to {s}?", "In what city is {s} based?"],
    'league': ["In what league does {s} play?", "Which league is {s} part of?"],
    'stadium': ["What is the home venue of {s}?", "Where does {s} play its home matches?"],
    'formed_in': ["In which city did the band {s} form?", "Where did the band {s} get its start?"],
    'band_country': ["Which country is the band {s} from?", "What is the home country of the band {s}?"],
    'developer': ["Which company developed {s}?", "Who makes {s}?"],
    'product_type': ["What kind of product is {s}?", "What type of product is {s}?"],
    'product_year': ["When was {s} introduced?", "In what year did {s} first come out?"],
    'uni_city': ["In which city is {s}?", "Where is {s} located?"],
    'uni_year': ["When was {s} founded?", "In what year was {s} established?"],
    'lang_family': ["Which language family does {s} belong to?", "To what family of languages does {s} belong?"],
    'script': ["What writing system is used for {s}?", "Which script is used to write {s}?"],
    'origin': ["Where did {s} originate?", "In which place did {s} begin?"],
    'scripture': ["What is the sacred text of {s}?", "Which scripture is central to {s}?"],
}

# Two-hop chains: noun phrase for the first hop, question frame for the second.
NP = {
    'author': "the author of {s}",
    'director': "the director of the film {s}",
    'founded_by': "the founder of {s}",
    'ceo': "the CEO of {s}",
    'developer': "the company that developed {s}",
    'hq': "the city where {s} has its headquarters",
    'born_in': "the city where {s} was born",
    'citizen_of': "the country of which {s} is a national",
    'company_country': "the home country of the company {s}",
    'plays_for': "the team that {s} plays for",
    'team_city': "the home city of {s}",
    'educated_at': "the university that {s} attended",
    'member_of': "the band that {s} belongs to",
    'formed_in': "the city where the band {s} was formed",
    'city_country': "the country in which {s} lies",
}
FRAME = {
    'born_in': "In which city was {np} born?",
    'citizen_of': "Which country is {np} a citizen of?",
    'died_in': "In which city did {np} die?",
    'hq': "In which city is {np} headquartered?",
    'ceo': "Who is the CEO of {np}?",
    'founded_by': "Who founded {np}?",
    'company_country': "Which country does {np} come from?",
    'city_country': "In which country is {np}?",
    'capital': "What is the capital of {np}?",
    'currency': "What currency is used in {np}?",
    'official_language': "What is the official language of {np}?",
    'continent': "On which continent is {np}?",
    'team_city': "In which city is {np} based?",
    'league': "In which league does {np} compete?",
    'stadium': "What is the home venue of {np}?",
    'uni_city': "In which city is {np} located?",
    'formed_in': "In which city was {np} formed?",
}
CHAINS = [
    ('author', 'born_in'), ('author', 'citizen_of'), ('author', 'died_in'),
    ('director', 'born_in'), ('director', 'citizen_of'),
    ('founded_by', 'born_in'), ('founded_by', 'citizen_of'),
    ('ceo', 'citizen_of'), ('ceo', 'born_in'),
    ('developer', 'hq'), ('developer', 'ceo'), ('developer', 'founded_by'), ('developer', 'company_country'),
    ('hq', 'city_country'), ('born_in', 'city_country'),
    ('citizen_of', 'capital'), ('citizen_of', 'currency'), ('citizen_of', 'official_language'),
    ('company_country', 'capital'), ('company_country', 'currency'),
    ('plays_for', 'team_city'), ('plays_for', 'league'), ('plays_for', 'stadium'),
    ('team_city', 'city_country'), ('educated_at', 'uni_city'),
    ('member_of', 'formed_in'), ('formed_in', 'city_country'), ('city_country', 'capital'),
    ('city_country', 'continent'),
]

THE_LEAGUES = {
    'Premier League', 'Bundesliga', '2. Bundesliga', 'Eredivisie', 'Primeira Liga', 'Süper Lig',
    'Saudi Pro League', 'Argentine Primera División', 'Campeonato Brasileiro Série A',
    'Scottish Premiership', 'National Basketball Association', 'National Football League',
    'National Hockey League', 'Indian Premier League', 'Pakistan Super League', 'County Championship',
}
NO_THE_PARTIES = {'Renaissance', 'United Russia', 'La Libertad Avanza', 'Servant of the People',
                  'Brothers of Italy', 'Morena', 'The Republicans'}
NO_THE_SCRIPTS = {'Chinese characters', 'kanji and kana'}

ALIASES = {
    'United States': ['United States', 'USA', 'United States of America', 'US', 'U.S.'],
    'United Kingdom': ['United Kingdom', 'UK', 'Britain', 'Great Britain'],
    'New York City': ['New York City', 'New York', 'NYC'],
    'Washington, D.C.': ['Washington, D.C.', 'Washington'],
    'US dollar': ['US dollar', 'United States dollar', 'dollar'],
    'Mandarin Chinese': ['Mandarin Chinese', 'Mandarin', 'Chinese'],
    'Czech Republic': ['Czech Republic', 'Czechia'],
    'Massachusetts Institute of Technology': ['Massachusetts Institute of Technology', 'MIT'],
    'California Institute of Technology': ['California Institute of Technology', 'Caltech'],
    'University of California, Berkeley': ['University of California, Berkeley', 'UC Berkeley'],
    'University College London': ['University College London', 'UCL'],
    'National Basketball Association': ['National Basketball Association', 'NBA'],
    'National Football League': ['National Football League', 'NFL'],
    'National Hockey League': ['National Hockey League', 'NHL'],
    'Major League Baseball': ['Major League Baseball', 'MLB'],
    'Major League Soccer': ['Major League Soccer', 'MLS'],
    'Indian Premier League': ['Indian Premier League', 'IPL'],
    'Advanced Micro Devices': ['Advanced Micro Devices', 'AMD'],
    'Paris Saint-Germain': ['Paris Saint-Germain', 'PSG'],
    'United Arab Emirates': ['United Arab Emirates', 'UAE'],
}

YEAR_RELS = {'company_year', 'book_year', 'film_year', 'product_year', 'uni_year'}
NOT_UPDATABLE = {'sport', 'team_sport'}
CITY_VALUE_RELS = {'born_in', 'died_in', 'hq', 'team_city', 'formed_in', 'uni_city', 'origin', 'capital'}
LANG_VALUE_RELS = {'native_language', 'official_language', 'book_language', 'film_language'}


def article(x):
    return ('an ' if x[0].lower() in 'aeiou' else 'a ') + x


def o_the(r, v):
    if r == 'league':
        return 'the ' + v if v in THE_LEAGUES else v
    if r == 'party':
        return v if v in NO_THE_PARTIES else 'the ' + v
    if r == 'script':
        return v if v in NO_THE_SCRIPTS else 'the ' + v
    return v


THE_NAMES = {'United States', 'United Kingdom', 'Netherlands', 'Czech Republic', 'Dominican Republic',
             'Philippines', 'United Arab Emirates', "Bahá'í Faith"}
THE_VALUE_RELS = {'citizen_of', 'company_country', 'band_country', 'city_country', 'educated_at'}


def with_the(name):
    if name in THE_NAMES or name.startswith('University of'):
        return 'the ' + name
    return name


def cap(text):
    return text[0].upper() + text[1:] if text.startswith('the ') else text


def render(s, r, v, ti):
    t = TEMPLATES[r][ti]
    ov = with_the(v) if r in THE_VALUE_RELS else v
    out = t.replace('{s}', with_the(display(s))).replace('{a_o}', article(v))
    out = out.replace('{o_the}', o_the(r, v)).replace('{o}', ov)
    return cap(out)


def display(name):
    # "The Shining (film)" is only disambiguated internally
    return name.replace(' (film)', '')


# ---------------------------------------------------------------------------
# Knowledge base construction
# ---------------------------------------------------------------------------
class KB:
    def __init__(self):
        self.F = {}          # (s, r) -> original value
        self.order = []
        self.group = {}      # (s, r) -> pool group
        self.kind = {}       # subject -> kind
        self.city = {}       # city -> country

    def subj(self, s, kind):
        assert self.kind.get(s, kind) == kind, (s, kind, self.kind.get(s))
        self.kind[s] = kind

    def add(self, s, r, v, group=None):
        if not v:
            return
        key = (s, r)
        assert key not in self.F, key
        assert r in TEMPLATES, r
        self.F[key] = v
        self.order.append(key)
        self.group[key] = group


def build_kb():
    kb = KB()
    countries = {}
    for name, cap, lang, cur, cont in COUNTRIES:
        kb.subj(name, 'country')
        countries[name] = cap
        kb.add(name, 'capital', cap)
        kb.add(name, 'official_language', lang)
        kb.add(name, 'currency', cur)
        kb.add(name, 'continent', cont)
        kb.city[cap] = name
    for c, country in CITIES:
        assert c not in kb.city, c
        kb.city[c] = country
    lang_of = {n: l for n, _, l, _, _ in COUNTRIES}

    def person(name, born, died, country, group):
        kb.subj(name, 'person')
        kb.add(name, 'born_in', born)
        kb.add(name, 'died_in', died)
        kb.add(name, 'citizen_of', country)

    def derived_lang(name, country):
        if name in LANG_OVERRIDE:
            return LANG_OVERRIDE[name]
        if country in NO_DERIVED_LANG or not country:
            return ''
        return lang_of[country]

    for name, sport, pos, team, born, country in ATHLETES:
        person(name, born, '', country, 'athlete')
        if not team or sport == 'motor racing':
            kb.add(name, 'sport', sport)   # team athletes are typed by their team instead
        kb.add(name, 'position', pos, group=sport)
        if sport == 'motor racing':
            kb.add(name, 'races_for', team, group=sport)
        else:
            kb.add(name, 'plays_for', team, group=sport)
    for name, born, died, country, lang, occ, edu, award in WRITERS:
        person(name, born, died, country, 'writer')
        kb.add(name, 'native_language', lang)
        kb.add(name, 'occupation', occ, group='writer')
        kb.add(name, 'educated_at', edu)
        kb.add(name, 'award', award, group='writer')
    for title, author, lang, year in BOOKS:
        kb.subj(title, 'book')
        kb.add(title, 'author', author)
        kb.add(title, 'book_language', lang)
    for name, city, country, genre in BANDS:
        kb.subj(name, 'band')
        kb.add(name, 'formed_in', city)
        kb.add(name, 'band_country', country)
        kb.add(name, 'genre', genre)
    for name, born, died, country, genre, instr, band in MUSICIANS:
        person(name, born, died, country, 'musician')
        kb.add(name, 'genre', genre)
        kb.add(name, 'instrument', instr)
        kb.add(name, 'member_of', band)
    for name, born, died, country, field, edu, award in SCIENTISTS:
        person(name, born, died, country, 'scientist')
        kb.add(name, 'field', field)
        kb.add(name, 'educated_at', edu)
        kb.add(name, 'award', award, group='scientist')
    for name, born, died, country, party, office, edu in POLITICIANS:
        person(name, born, died, country, 'politician')
        kb.add(name, 'party', party, group=country)
        kb.add(name, 'position_held', office, group=country)
        kb.add(name, 'educated_at', edu)
    for name, born, died, country, edu, occ in BUSINESS:
        person(name, born, died, country, 'business')
        kb.add(name, 'educated_at', edu)
    for name, hq, founder, ceo, ind, country, year in COMPANIES:
        kb.subj(name, 'company')
        kb.add(name, 'hq', hq)
        kb.add(name, 'founded_by', founder, group='company')
        kb.add(name, 'ceo', ceo)
        kb.add(name, 'industry', ind)
        kb.add(name, 'company_country', country)
    for name, dev, ptype, year in PRODUCTS:
        kb.subj(name, 'product')
        kb.add(name, 'developer', dev)
        kb.add(name, 'product_type', ptype)
    for name, city, league, sport, venue in TEAMS:
        kb.subj(name, 'team')
        kb.add(name, 'team_city', city)
        kb.add(name, 'league', league, group=sport)
        kb.add(name, 'stadium', venue, group=sport)
    for name, city, year in UNIVERSITIES:
        kb.subj(name, 'university')
        kb.add(name, 'uni_city', city)
    for name, born, died, country in DIRECTORS:
        person(name, born, died, country, 'director')
    for title, director, lang, year in FILMS:
        kb.subj(title, 'film')
        kb.add(title, 'director', director)
        kb.add(title, 'film_language', lang)
        kb.add(title, 'film_year', year)
    for name, born, died, country in FOUNDERS:
        person(name, born, died, country, 'religious_founder')
    for name, founder, origin, scripture in RELIGIONS:
        kb.subj(name, 'religion')
        kb.add(name, 'founded_by', founder, group='religion')
        kb.add(name, 'origin', origin)
        kb.add(name, 'scripture', scripture)
    for name, fam, script in LANGUAGES:
        kb.subj(name, 'language')
        kb.add(name, 'lang_family', fam)
        kb.add(name, 'script', script)
    # every city that appears as a value gets a "city in country" fact;
    # the remaining hand-listed cities still serve as counterfactual update values
    referenced = {v for v in kb.F.values()}
    for c, country in kb.city.items():
        if c not in referenced:
            continue
        kb.subj(c, 'city')
        kb.add(c, 'city_country', country)

    # ---- referential integrity -------------------------------------------
    F = kb.F
    for (s, r), v in F.items():
        if r in CITY_VALUE_RELS:
            assert v in kb.city, ('unknown city', s, r, v)
        if r in ('citizen_of', 'company_country', 'band_country', 'city_country'):
            assert v in countries, ('unknown country', s, r, v)
        if r in LANG_VALUE_RELS:
            assert kb.kind.get(v) == 'language', ('unknown language', s, r, v)
        if r in ('author', 'director', 'founded_by', 'ceo'):
            assert kb.kind.get(v) == 'person', ('unknown person', s, r, v)
        if r == 'educated_at':
            assert kb.kind.get(v) == 'university', ('unknown university', s, r, v)
        if r in ('plays_for', 'races_for'):
            assert kb.kind.get(v) == 'team', ('unknown team', s, r, v)
        if r == 'developer':
            assert kb.kind.get(v) == 'company', ('unknown company', s, r, v)
        if r == 'member_of':
            assert kb.kind.get(v) == 'band', ('unknown band', s, r, v)
    return kb


# ---------------------------------------------------------------------------
# Update machinery
# ---------------------------------------------------------------------------
class Gen:
    def __init__(self, kb, rng):
        self.kb = kb
        self.rng = rng
        self.upd = {}   # (s, r) -> list of new values in order
        self.req = {}   # (s, r) -> set of r2 relations the value must support
        F = kb.F
        self.pools = {}
        for key, v in F.items():
            self.pools.setdefault((key[1], kb.group[key]), set()).add(v)
            self.pools.setdefault((key[1], '*'), set()).add(v)
        self.pools = {k: sorted(v) for k, v in self.pools.items()}
        self.all_cities = sorted(kb.city)
        self.all_countries = sorted(n for n, k in kb.kind.items() if k == 'country')
        self.langs = sorted({v for (s, r), v in F.items() if r in LANG_VALUE_RELS})
        self.writers = sorted({v for (s, r), v in F.items() if r == 'author'})
        self.directors = sorted({v for (s, r), v in F.items() if r == 'director'})
        self.business = sorted(row[0] for row in BUSINESS)
        self.rel_founders = sorted(row[0] for row in FOUNDERS)
        self.companies = sorted(n for n, k in kb.kind.items() if k == 'company')
        self.universities = sorted(n for n, k in kb.kind.items() if k == 'university')
        self.bands = sorted(n for n, k in kb.kind.items() if k == 'band')

    def current(self, s, r):
        if (s, r) in self.upd:
            return self.upd[(s, r)][-1]
        return self.kb.F.get((s, r))

    def history(self, s, r):
        if (s, r) not in self.kb.F:
            return []
        return [self.kb.F[(s, r)]] + self.upd.get((s, r), [])

    def candidates(self, s, r):
        kb, rng, F = self.kb, self.rng, self.kb.F
        v0 = F[(s, r)]
        g = kb.group[(s, r)]
        if r in YEAR_RELS:
            y = int(v0)
            return [str(y + d) for d in range(-40, 41) if abs(d) >= 3 and y + d <= 2025]
        if r in ('born_in', 'died_in', 'formed_in', 'origin'):
            return self.all_cities
        if r in ('hq', 'team_city', 'uni_city', 'capital'):
            same = [c for c in self.all_cities if kb.city[c] == kb.city[v0]]
            if r == 'capital':
                same = [c for c in self.all_cities if kb.city[c] == s]
                return same if len(same) >= 3 else self.all_cities
            return same if len(same) >= 4 and rng.random() < 0.6 else self.all_cities
        if r in ('citizen_of', 'company_country', 'band_country', 'city_country'):
            return self.all_countries
        if r in LANG_VALUE_RELS:
            return self.langs
        if r in ('position', 'plays_for', 'races_for', 'league', 'stadium', 'occupation', 'award'):
            return self.pools[(r, g)]
        if r in ('party', 'position_held'):
            p = self.pools[(r, g)]
            return p if len(p) >= 3 else self.pools[(r, '*')]
        if r == 'founded_by':
            return self.rel_founders if g == 'religion' else self.business
        if r == 'ceo':
            return self.business
        if r == 'author':
            return self.writers
        if r == 'director':
            return self.directors
        if r == 'developer':
            return self.companies
        if r == 'educated_at':
            return self.universities
        if r == 'member_of':
            return self.bands
        return self.pools[(r, '*')]

    def new_value(self, s, r, extra_req=()):
        prev = set(self.history(s, r))
        reqs = set(self.req.get((s, r), set())) | set(extra_req)
        cands = [c for c in self.candidates(s, r) if c not in prev and c != s]
        cands = [c for c in cands if all((c, r2) in self.kb.F for r2 in reqs)]
        if not cands:
            return None
        return self.rng.choice(cands)

    def apply(self, s, r, v):
        assert v not in self.history(s, r)
        self.upd.setdefault((s, r), []).append(v)


def resolve_chain(g, s, r1, r2):
    mid = g.current(s, r1)
    return mid, g.current(mid, r2)


def chain_outdated(g, s, r1, r2, gold):
    out = []
    for m in g.history(s, r1):
        for v in g.history(m, r2):
            if v != gold and v not in out:
                out.append(v)
    return out


def generate():
    rng = random.Random(SEED)
    kb = build_kb()
    F = kb.F
    g = Gen(kb, rng)

    # ---- 1. two-hop chain candidates, with forced updates -----------------
    by_type = {}
    for (s, r1), mid in F.items():
        for (a, b) in CHAINS:
            if a == r1 and (mid, b) in F:
                by_type.setdefault((a, b), []).append(s)
    types = sorted(by_type)
    for t in types:
        rng.shuffle(by_type[t])
    chains = []
    used_s_r1 = set()
    used_pairs = set()
    i = 0
    while len(chains) < N_CHAIN_CANDIDATES:
        t = types[i % len(types)]
        i += 1
        lst = by_type[t]
        while lst:
            s = lst.pop()
            r1, r2 = t
            mid = F[(s, r1)]
            if (s, r1) in used_s_r1 or (s, r1) in used_pairs or (mid, r2) in used_pairs:
                continue
            chains.append((s, r1, r2))
            used_s_r1.add((s, r1))
            used_pairs.add((s, r1))
            g.req.setdefault((s, r1), set()).add(r2)
            break
        if i > 10000:
            break

    for (s, r1, r2) in chains:
        mid = F[(s, r1)]
        old_ans = F[(mid, r2)]
        mode = rng.choices(['h1', 'h2', 'both'], weights=[4, 3, 3])[0]
        if (mid, r2) in g.upd:
            mode = 'h1'
        if mode in ('h1', 'both'):
            cands = [c for c in g.candidates(s, r1)
                     if c != mid and c != s and (c, r2) in F and g.current(c, r2) != old_ans]
            if not cands:
                mode = 'h2'
            else:
                new_mid = rng.choice(cands)
                g.apply(s, r1, new_mid)
                if mode == 'both' and (new_mid, r2) not in g.upd:
                    v = g.new_value(new_mid, r2)
                    if v is not None and v != old_ans:
                        g.apply(new_mid, r2, v)
        if mode == 'h2' and (mid, r2) not in g.upd:
            v = g.new_value(mid, r2)
            if v is not None:
                g.apply(mid, r2, v)

    # ---- 2. random single updates up to the target ------------------------
    updatable = sorted({r for (_, r) in F} - NOT_UPDATABLE)
    by_rel = {}
    for key in kb.order:
        if key[1] in updatable:
            by_rel.setdefault(key[1], []).append(key)
    guard = 0
    while len(g.upd) < TARGET_UPDATED_PAIRS and guard < 100000:
        guard += 1
        r = rng.choice(updatable)
        s, _ = rng.choice(by_rel[r])
        if (s, r) in g.upd:
            continue
        v = g.new_value(s, r)
        if v is not None:
            g.apply(s, r, v)

    # ---- 3. second updates on some pairs ----------------------------------
    keys = sorted(g.upd)
    rng.shuffle(keys)
    twice = []
    for key in keys:
        if len(twice) >= TARGET_TWICE:
            break
        v = g.new_value(*key)
        if v is not None:
            g.apply(key[0], key[1], v)
            twice.append(key)

    # ---- 4. positions in the list -----------------------------------------
    pos = {}
    for key in kb.order:
        pos[key] = [rng.random()]
    for key, vals in g.upd.items():
        p = pos[key][0]
        for _ in vals:
            p = p + (1.0 - p) * rng.uniform(0.03, 1.0)
            pos[key].append(p)
    tmpl = {key: rng.randrange(len(TEMPLATES[key[1]])) for key in kb.order}
    entries = []
    for key in kb.order:
        hist = g.history(*key)
        for p, v in zip(pos[key], hist):
            entries.append((p, key[0], key[1], v))
    entries.sort(key=lambda e: e[0])
    facts, meta = [], []
    for i, (_, s, r, v) in enumerate(entries):
        facts.append(f"{i}. {render(s, r, v, tmpl[(s, r)])}")
        meta.append((s, r, v))

    # ---- 5. single-hop questions ------------------------------------------
    def answers_for(v):
        return list(ALIASES.get(v, [v]))

    single, single_meta = [], []
    chosen = list(twice)
    rest = [k for k in sorted(g.upd) if k not in twice]
    rng.shuffle(rest)
    rel_buckets = {}
    for k in rest:
        rel_buckets.setdefault(k[1], []).append(k)
    rels = sorted(rel_buckets)
    while len(chosen) < N_SINGLE and any(rel_buckets.values()):
        for r in rels:
            if rel_buckets[r] and len(chosen) < N_SINGLE:
                chosen.append(rel_buckets[r].pop())
    rng.shuffle(chosen)
    for (s, r) in chosen:
        gold = g.current(s, r)
        q = rng.choice(QUESTIONS[r]).replace('{s}', with_the(display(s)))
        q = q[0].upper() + q[1:]
        outdated = [v for v in g.history(s, r) if v != gold]
        single.append({'q': q, 'answers': answers_for(gold), 'outdated': outdated})
        single_meta.append((s, r))

    # ---- 6. multi-hop questions -------------------------------------------
    valid = []
    for (s, r1, r2) in chains:
        mid, gold = resolve_chain(g, s, r1, r2)
        if gold is None:
            continue
        touched = (s, r1) in g.upd or (mid, r2) in g.upd or (F[(s, r1)], r2) in g.upd
        outdated = chain_outdated(g, s, r1, r2, gold)
        if not touched or not outdated or gold in outdated:
            continue
        valid.append((s, r1, r2, gold, outdated))
    by_t = {}
    for c in valid:
        by_t.setdefault((c[1], c[2]), []).append(c)
    picked = []
    ts = sorted(by_t)
    while len(picked) < N_MULTI and any(by_t.values()):
        for t in ts:
            if by_t[t] and len(picked) < N_MULTI:
                picked.append(by_t[t].pop(0))
    rng.shuffle(picked)
    multi, multi_meta = [], []
    for (s, r1, r2, gold, outdated) in picked:
        np_ = NP[r1].replace('{s}', with_the(display(s)))
        q = FRAME[r2].replace('{np}', np_)
        multi.append({'q': q, 'answers': answers_for(gold), 'outdated': outdated})
        multi_meta.append((s, r1, r2))

    data = {'facts': facts, 'single_hop': single, 'multi_hop': multi}
    info = {
        'meta': meta, 'single_meta': single_meta, 'multi_meta': multi_meta,
        'updated_pairs': len(g.upd), 'twice': len(twice),
        'relations': sorted({r for (_, r) in F}),
        'base_facts': len(F),
    }
    return data, info


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
def validate(data, info):
    facts = data['facts']
    meta = info['meta']
    assert len(facts) == len(meta)
    for i, f in enumerate(facts):
        num, _, text = f.partition('. ')
        assert num == str(i), ('serial not consecutive', i, f)
        s, r, v = meta[i]
        assert display(s) in text, ('subject missing from fact', f)
        assert v in text, ('value missing from fact', f)
    newest, versions = {}, {}
    for i, (s, r, v) in enumerate(meta):
        newest[(s, r)] = (i, v)          # later serial overwrites -> highest serial wins
        versions.setdefault((s, r), []).append(v)
    upd_pairs = [k for k, vs in versions.items() if len(vs) > 1]
    twice = [k for k, vs in versions.items() if len(vs) > 2]
    for k, vs in versions.items():
        assert len(set(vs)) == len(vs), ('repeated value in an update chain', k, vs)

    assert len(data['single_hop']) == N_SINGLE
    for q, (s, r) in zip(data['single_hop'], info['single_meta']):
        assert (s, r) in upd_pairs, ('single-hop not about an updated pair', q)
        assert q['answers'][0] == newest[(s, r)][1], ('single-hop gold != newest', q)
        assert q['outdated'] and q['answers'][0] not in q['outdated']
        assert set(q['outdated']) == set(versions[(s, r)][:-1])
        assert q['q'].endswith('?')

    assert len(data['multi_hop']) == N_MULTI
    for q, (s, r1, r2) in zip(data['multi_hop'], info['multi_meta']):
        assert (s, r1) in newest, ('hop 1 fact missing', q)
        mid = newest[(s, r1)][1]
        assert (mid, r2) in newest, ('hop 2 fact missing', q)
        gold = newest[(mid, r2)][1]
        assert q['answers'][0] == gold, ('multi-hop gold != chain over newest values', q)
        assert (s, r1) in upd_pairs or (mid, r2) in upd_pairs or \
            any((m, r2) in upd_pairs for m in versions[(s, r1)]), ('no updated hop', q)
        assert q['outdated'] and gold not in q['outdated']
    qs = [q['q'] for q in data['single_hop'] + data['multi_hop']]
    assert len(set(qs)) == len(qs), 'duplicate questions'
    # question text must not reproduce any fact sentence
    fact_texts = {f.partition('. ')[2].rstrip('.') for f in facts}
    for q in qs:
        assert q.rstrip('?') not in fact_texts

    n_rel = len(info['relations'])
    assert 5700 <= len(facts) <= 6300, len(facts)
    assert n_rel >= 30, n_rel
    assert 150 <= len(upd_pairs) <= 170, len(upd_pairs)
    assert 25 <= len(twice) <= 35, len(twice)
    return {
        'facts': len(facts), 'base_facts': info['base_facts'], 'relation_types': n_rel,
        'updated_pairs': len(upd_pairs), 'updated_twice': len(twice),
        'update_facts': len(facts) - info['base_facts'],
        'single_hop': len(data['single_hop']), 'multi_hop': len(data['multi_hop']),
    }


def main():
    data, info = generate()
    stats = validate(data, info)
    out = os.path.join(HERE, 'set1.json')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    # re-validate from the written file
    with open(out, encoding='utf-8') as fh:
        again = json.load(fh)
    assert again == data
    validate(again, info)
    print(json.dumps(stats, indent=1))
    print('validation passed')


if __name__ == '__main__':
    main()
