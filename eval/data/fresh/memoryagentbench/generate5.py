#!/usr/bin/env python3
"""Build fresh FactConsolidation-style test set 5 (set5.json + README5.md).

Standard library only, fixed seed, deterministic. The script builds the set,
validates it, writes set5.json, then re-reads the written file and validates
it again. Run from any folder: python3 generate5.py
"""
import json
import math
import os
import random
import re
import sys

SEED = 20261211
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "set5.json")
README = os.path.join(HERE, "README5.md")

TARGET_FACTS = 6000
N_SINGLE = 60
N_MH2 = 80
N_MH3 = 40
N_UPDATED = 160          # subject+relation pairs with at least one update
N_TWICE = 30             # of those, pairs updated twice
N_ANCHORS = N_UPDATED - N_SINGLE  # updates placed to serve multi-hop chains


def lines(block):
    return [l.strip() for l in block.strip().split("\n") if l.strip()]


# ---------------------------------------------------------------------------
# Entity tables (hand-written, real-world names)
# ---------------------------------------------------------------------------

PEOPLE = lines("""
Albert Einstein
Isaac Newton
Marie Curie
Pierre Curie
Irène Joliot-Curie
Charles Darwin
Erasmus Darwin
Niels Bohr
Galileo Galilei
Nikola Tesla
Ada Lovelace
Alan Turing
Rosalind Franklin
Richard Feynman
Stephen Hawking
Max Planck
Werner Heisenberg
Erwin Schrödinger
Dmitri Mendeleev
Louis Pasteur
Gregor Mendel
Srinivasa Ramanujan
C. V. Raman
Homi J. Bhabha
Tu Youyou
Lise Meitner
Enrico Fermi
Carl Sagan
Jane Goodall
Katherine Johnson
Grace Hopper
John von Neumann
Emmy Noether
Michael Faraday
James Clerk Maxwell
William Shakespeare
Jane Austen
Charles Dickens
Leo Tolstoy
Fyodor Dostoevsky
Mark Twain
Ernest Hemingway
Virginia Woolf
George Orwell
Gabriel García Márquez
Toni Morrison
Chinua Achebe
Haruki Murakami
Rabindranath Tagore
R. K. Narayan
Arundhati Roy
Salman Rushdie
J. K. Rowling
Stephen King
Agatha Christie
Thomas Hardy
Mary Shelley
Percy Bysshe Shelley
Bram Stoker
Frank Herbert
Margaret Mitchell
Louisa May Alcott
Mario Puzo
Michael Crichton
Peter Benchley
Suzanne Collins
Franz Kafka
Jorge Luis Borges
Isabel Allende
Kazuo Ishiguro
Orhan Pamuk
Margaret Atwood
Johann Sebastian Bach
Carl Philipp Emanuel Bach
Wolfgang Amadeus Mozart
Ludwig van Beethoven
Frédéric Chopin
John Lennon
Julian Lennon
Paul McCartney
George Harrison
Ringo Starr
Freddie Mercury
Brian May
David Bowie
Elton John
Michael Jackson
Janet Jackson
Madonna
Prince
Bob Marley
Bob Dylan
Louis Armstrong
Ella Fitzgerald
Miles Davis
Robbie Williams
Chris Martin
Ricky Martin
George Michael
Taylor Swift
Beyoncé
Adele
Shakira
A. R. Rahman
Lata Mangeshkar
Kurt Cobain
Bono
Mick Jagger
Thom Yorke
Björk
Ed Sheeran
Tom Hanks
Tom Hardy
Harrison Ford
Meryl Streep
Robin Williams
Michael B. Jordan
Samuel L. Jackson
Chris Hemsworth
Liam Hemsworth
Emma Watson
Emma Stone
Emma Thompson
Kate Winslet
Leonardo DiCaprio
Jack Nicholson
Steve Martin
Denzel Washington
Cate Blanchett
Shah Rukh Khan
Amitabh Bachchan
Priyanka Chopra
Jackie Chan
Penélope Cruz
Marlon Brando
Al Pacino
Audrey Hepburn
Morgan Freeman
Scarlett Johansson
Keanu Reeves
Natalie Portman
Timothée Chalamet
Steven Spielberg
Stanley Kubrick
Francis Ford Coppola
Sofia Coppola
Martin Scorsese
Peter Jackson
Christopher Nolan
Akira Kurosawa
Satyajit Ray
Alfred Hitchcock
Quentin Tarantino
Greta Gerwig
Denis Villeneuve
Bong Joon-ho
Hayao Miyazaki
Ridley Scott
James Cameron
Kathryn Bigelow
Guillermo del Toro
Pedro Almodóvar
David Lynch
Ang Lee
Woody Allen
Michael Jordan
Serena Williams
Venus Williams
Lionel Messi
Cristiano Ronaldo
Ronaldinho
Ronaldo Nazário
Pelé
Diego Maradona
Usain Bolt
Roger Federer
Rafael Nadal
Novak Djokovic
Sachin Tendulkar
Virat Kohli
Lance Armstrong
Neil Armstrong
Jack Nicklaus
Tiger Woods
Muhammad Ali
Simone Biles
LeBron James
Kobe Bryant
Zinedine Zidane
Johan Cruyff
Pep Guardiola
José Mourinho
Alex Ferguson
Jürgen Klopp
Carlo Ancelotti
Arsène Wenger
Wayne Gretzky
Michael Phelps
Bill Clinton
Hillary Clinton
John Adams
John Quincy Adams
Abraham Lincoln
Winston Churchill
Nelson Mandela
Mahatma Gandhi
Jawaharlal Nehru
Indira Gandhi
Angela Merkel
Margaret Thatcher
Charles de Gaulle
Barack Obama
Michelle Obama
Theodore Roosevelt
Franklin D. Roosevelt
Eleanor Roosevelt
Golda Meir
Jacinda Ardern
Lee Kuan Yew
Kofi Annan
Simón Bolívar
Benazir Bhutto
Julius Nyerere
Steve Jobs
Steve Wozniak
Bill Gates
Paul Allen
Henry Ford
Elon Musk
Jeff Bezos
Larry Page
Sergey Brin
Mark Zuckerberg
Warren Buffett
Jack Ma
Ratan Tata
Jamsetji Tata
Akio Morita
Masaru Ibuka
Soichiro Honda
Kiichiro Toyoda
Walt Disney
Roy O. Disney
Coco Chanel
Ingvar Kamprad
Satya Nadella
Sundar Pichai
Tim Cook
Indra Nooyi
Jensen Huang
Lisa Su
Oprah Winfrey
Richard Branson
Howard Schultz
Phil Knight
Adi Dassler
Rudolf Dassler
Estée Lauder
Mukesh Ambani
Dhirubhai Ambani
Lee Byung-chul
Masayoshi Son
Frank Lloyd Wright
Zaha Hadid
Le Corbusier
Antoni Gaudí
I. M. Pei
Frank Gehry
Norman Foster
Renzo Piano
Ludwig Mies van der Rohe
Oscar Niemeyer
Jørn Utzon
Gustave Eiffel
William Van Alen
Christopher Wren
Tadao Ando
Rem Koolhaas
Pablo Picasso
Vincent van Gogh
Frida Kahlo
Diego Rivera
Leonardo da Vinci
Michelangelo
Claude Monet
Salvador Dalí
Rembrandt
Andy Warhol
Georgia O'Keeffe
Yayoi Kusama
M. F. Husain
Raja Ravi Varma
""")

CITIES = lines("""
New York City
Los Angeles
Chicago
Houston
San Francisco
Seattle
Boston
Miami
Atlanta
Detroit
Washington, D.C.
Toronto
Montreal
Vancouver
Mexico City
Guadalajara
Guatemala City
Panama City
Havana
Bogotá
Lima
Santiago
Buenos Aires
São Paulo
Rio de Janeiro
Brasília
Caracas
Quito
Montevideo
London
Manchester
Liverpool
Birmingham
Edinburgh
Glasgow
Dublin
Paris
Lyon
Marseille
Berlin
Munich
Hamburg
Frankfurt
Cologne
Vienna
Zurich
Geneva
Amsterdam
Rotterdam
Brussels
Antwerp
Madrid
Barcelona
Seville
Valencia
Lisbon
Porto
Rome
Milan
Naples
Turin
Florence
Venice
Athens
Istanbul
Ankara
Warsaw
Kraków
Prague
Budapest
Bucharest
Sofia
Belgrade
Zagreb
Stockholm
Oslo
Copenhagen
Helsinki
Reykjavík
Moscow
Saint Petersburg
Kyiv
Minsk
Tbilisi
Cairo
Alexandria
Algiers
Tunis
Casablanca
Lagos
Abuja
Accra
Dakar
Nairobi
Addis Ababa
Kinshasa
Johannesburg
Cape Town
Kampala
Dar es Salaam
Luanda
Kuwait City
Riyadh
Jeddah
Dubai
Abu Dhabi
Doha
Tehran
Baghdad
Jerusalem
Tel Aviv
Beirut
Amman
Karachi
Lahore
Islamabad
Delhi
Mumbai
Kolkata
Chennai
Bengaluru
Hyderabad
Pune
Dhaka
Kathmandu
Colombo
Bangkok
Hanoi
Ho Chi Minh City
Kuala Lumpur
Jakarta
Manila
Beijing
Shanghai
Shenzhen
Guangzhou
Hong Kong
Taipei
Seoul
Busan
Tokyo
Osaka
Kyoto
Nagoya
Sydney
Melbourne
Perth
Auckland
Wellington
""")

COUNTRIES = lines("""
the United States
Canada
Mexico
Guatemala
Panama
Cuba
Colombia
Peru
Chile
Argentina
Brazil
Venezuela
Ecuador
Uruguay
the United Kingdom
Ireland
France
Germany
Austria
Switzerland
the Netherlands
Belgium
Spain
Portugal
Italy
Greece
Turkey
Poland
the Czech Republic
Hungary
Romania
Bulgaria
Serbia
Croatia
Sweden
Norway
Denmark
Finland
Iceland
Russia
Ukraine
Belarus
Georgia
Egypt
Algeria
Tunisia
Morocco
Nigeria
Niger
Ghana
Senegal
Kenya
Ethiopia
the Democratic Republic of the Congo
the Republic of the Congo
South Africa
Uganda
Tanzania
Angola
Kuwait
Saudi Arabia
the United Arab Emirates
Qatar
Iran
Iraq
Israel
Lebanon
Jordan
Pakistan
India
Bangladesh
Nepal
Sri Lanka
Thailand
Vietnam
Malaysia
Indonesia
the Philippines
China
South Korea
North Korea
Japan
Australia
New Zealand
""")

LANGUAGES = lines("""
English
Spanish
Portuguese
French
German
Italian
Dutch
Russian
Polish
Ukrainian
Czech
Swedish
Norwegian
Danish
Finnish
Hungarian
Greek
Turkish
Arabic
Hebrew
Persian
Hindi
Bengali
Urdu
Tamil
Telugu
Punjabi
Marathi
Mandarin Chinese
Cantonese
Japanese
Korean
Vietnamese
Thai
Indonesian
Malay
Swahili
Yoruba
Amharic
Zulu
Tagalog
Romanian
Serbian
Croatian
""")

CURRENCIES = lines("""
the United States dollar
the Canadian dollar
the Australian dollar
the New Zealand dollar
the Hong Kong dollar
the Singapore dollar
the euro
the pound sterling
the Swiss franc
the Japanese yen
the Chinese yuan
the South Korean won
the Indian rupee
the Pakistani rupee
the Sri Lankan rupee
the Nepalese rupee
the Russian ruble
the Belarusian ruble
the Mexican peso
the Argentine peso
the Philippine peso
the Chilean peso
the Colombian peso
the Brazilian real
the Turkish lira
the Swedish krona
the Norwegian krone
the Danish krone
the Icelandic króna
the South African rand
the Nigerian naira
the Kenyan shilling
the Egyptian pound
the Saudi riyal
the Qatari riyal
the UAE dirham
the Moroccan dirham
the Thai baht
the Indonesian rupiah
the Polish złoty
the Hungarian forint
the Israeli new shekel
""")

COMPANIES = lines("""
Apple
Microsoft
Google
Amazon
Meta
Netflix
Tesla
SpaceX
Nvidia
Intel
AMD
IBM
Oracle
Samsung Electronics
Samsung Heavy Industries
Sony
Sony Music
Panasonic
Toshiba
Nintendo
Toyota
Honda
Nissan
Mitsubishi Motors
Mitsubishi Electric
Hyundai
Kia
LG Electronics
General Motors
General Electric
General Mills
General Dynamics
Ford Motor Company
Chrysler
Boeing
Airbus
Lockheed Martin
American Airlines
American Express
Delta Air Lines
Emirates
Lufthansa
British Airways
Air India
Volkswagen
BMW
Mercedes-Benz
Porsche
Ferrari
Fiat
Renault
Peugeot
Volvo
Siemens
Bosch
BASF
Bayer
Nestlé
Unilever
Procter & Gamble
Coca-Cola
PepsiCo
McDonald's
Starbucks
Nike
Adidas
Puma
IKEA
H&M
Inditex
Chanel
Louis Vuitton
Gucci
The Walt Disney Company
Warner Bros.
Paramount Pictures
Universal Pictures
Columbia Pictures
20th Century Studios
Pixar
Studio Ghibli
Lionsgate
Metro-Goldwyn-Mayer
Penguin Random House
HarperCollins
Simon & Schuster
Bloomsbury Publishing
Macmillan Publishers
Hachette Livre
Scholastic
Faber and Faber
EMI
Universal Music Group
Warner Music Group
Atlantic Records
Columbia Records
Capitol Records
Island Records
Def Jam Recordings
Parlophone
Tata Motors
Tata Steel
Tata Consultancy Services
Infosys
Wipro
Reliance Industries
Alibaba
Tencent
Baidu
Huawei
Xiaomi
Lenovo
ByteDance
Spotify
Ericsson
Nokia
Philips
Shell
BP
ExxonMobil
Saudi Aramco
HSBC
Barclays
JPMorgan Chase
Goldman Sachs
Deutsche Bank
Visa
Mastercard
Heineken
Red Bull
Uber
Airbnb
""")

PRODUCTS = lines("""
the iPhone
the iPad
the iPod
the Macintosh
the Walkman
the PlayStation
the PlayStation 2
the Xbox
the Xbox 360
the Game Boy
the Nintendo Switch
the Wii
the Kindle
the Model T
the Model S
the Model 3
the Volkswagen Beetle
the Volkswagen Golf
the Mini
the Toyota Corolla
the Toyota Prius
the Honda Civic
the Ford Mustang
the Boeing 747
the Airbus A380
the Concorde
the Galaxy S
the Pixel
the ThinkPad
the Surface
the Android operating system
the Windows operating system
the Air Jordan
the Stan Smith
the Big Mac
the Rubik's Cube
the Polaroid SX-70
the Etch A Sketch
the Tamagotchi
the BlackBerry
the Nokia 3310
the Segway
the Vespa
the Fiat 500
the Lamborghini Countach
the Porsche 911
the Range Rover
the Jeep Wrangler
the Tata Nano
the Royal Enfield Bullet
""")

UNIVERSITIES = lines("""
Harvard University
Yale University
Princeton University
Stanford University
the Massachusetts Institute of Technology
the California Institute of Technology
Columbia University
the University of Chicago
the University of California, Berkeley
Cornell University
the University of Oxford
the University of Cambridge
Imperial College London
University College London
the London School of Economics
the University of Edinburgh
Trinity College Dublin
Sorbonne University
École Polytechnique
ETH Zurich
the University of Zurich
Heidelberg University
Humboldt University of Berlin
Ludwig Maximilian University of Munich
the University of Vienna
the University of Bologna
Sapienza University of Rome
the University of Salamanca
the University of Lisbon
KU Leuven
the University of Amsterdam
Leiden University
Uppsala University
the University of Copenhagen
the University of Helsinki
Moscow State University
Charles University
Jagiellonian University
the University of Tokyo
Kyoto University
Seoul National University
Peking University
Tsinghua University
the National University of Singapore
the University of Hong Kong
the Indian Institute of Science
the Indian Institute of Technology Bombay
the University of Delhi
the University of Calcutta
Jawaharlal Nehru University
the University of Melbourne
the University of Sydney
the Australian National University
the University of Toronto
McGill University
the University of Cape Town
the University of Lagos
Cairo University
the University of Buenos Aires
the National Autonomous University of Mexico
the University of São Paulo
""")

# Books and films deliberately share many titles.
BOOKS = lines("""
Dune
Jaws
The Godfather
The Shining
Jurassic Park
Little Women
Gone with the Wind
The Hunger Games
Frankenstein
Dracula
Pride and Prejudice
Norwegian Wood
Beloved
The Great Gatsby
To Kill a Mockingbird
Never Let Me Go
The Remains of the Day
Murder on the Orient Express
Les Misérables
Carrie
Misery
War and Peace
Crime and Punishment
Anna Karenina
Nineteen Eighty-Four
Animal Farm
One Hundred Years of Solitude
Things Fall Apart
Kafka on the Shore
The God of Small Things
Midnight's Children
Moby-Dick
The Old Man and the Sea
Great Expectations
Oliver Twist
A Tale of Two Cities
Mrs Dalloway
The Trial
The Metamorphosis
The House of the Spirits
My Name Is Red
The Handmaid's Tale
And Then There Were None
Tess of the d'Urbervilles
Far from the Madding Crowd
Malgudi Days
The Lord of the Rings
The Hobbit
Don Quixote
The Little Prince
The Count of Monte Cristo
book:A Brief History of Time
book:On the Origin of Species
book:The Selfish Gene
book:Cosmos
book:Silent Spring
book:Sapiens
book:Gitanjali
book:Ficciones
book:The Double Helix
""")

FILMS = lines("""
Dune
Jaws
The Godfather
The Shining
Jurassic Park
Little Women
Gone with the Wind
The Hunger Games
Frankenstein
Dracula
Pride and Prejudice
Norwegian Wood
Beloved
The Great Gatsby
To Kill a Mockingbird
Never Let Me Go
The Remains of the Day
Murder on the Orient Express
Les Misérables
Carrie
Misery
Titanic
Avatar
Inception
Interstellar
Oppenheimer
The Dark Knight
Pulp Fiction
Schindler's List
E.T. the Extra-Terrestrial
Star Wars
Raiders of the Lost Ark
Casablanca
Psycho
Vertigo
2001: A Space Odyssey
Taxi Driver
Goodfellas
Rashomon
Seven Samurai
Pather Panchali
Spirited Away
My Neighbor Totoro
Parasite
Crouching Tiger, Hidden Dragon
Pan's Labyrinth
Barbie
Lady Bird
Arrival
Blade Runner
Alien
Gladiator
King Kong
The Hurt Locker
Forrest Gump
The Matrix
Sholay
Lagaan
Dilwale Dulhania Le Jayenge
Amélie
""")

ALBUMS = lines("""
Abbey Road
Revolver
Sgt. Pepper's Lonely Hearts Club Band
The Dark Side of the Moon
The Wall
Wish You Were Here
A Night at the Opera
OK Computer
Kid A
Nevermind
In Utero
Thriller
Back in Black
Led Zeppelin IV
Hotel California
Rumours
Born to Run
Purple Rain
Appetite for Destruction
The Joshua Tree
Achtung Baby
Parachutes
A Rush of Blood to the Head
Definitely Maybe
Exile on Main St.
Sticky Fingers
London Calling
Master of Puppets
Paranoid
The Velvet Underground & Nico
Pet Sounds
Blue Lines
Homogenic
Random Access Memories
Discovery
Is This It
Elephant
Ten
The Queen Is Dead
Kind of Blue
Highway 61 Revisited
Hybrid Theory
""")

BANDS = lines("""
The Beatles
The Rolling Stones
Pink Floyd
Queen
Led Zeppelin
Radiohead
Nirvana
Coldplay
U2
Oasis
Blur
The Clash
Metallica
Black Sabbath
The Velvet Underground
The Beach Boys
Massive Attack
Daft Punk
The Strokes
The White Stripes
Pearl Jam
The Smiths
AC/DC
Eagles
Fleetwood Mac
Guns N' Roses
ABBA
Bee Gees
Arctic Monkeys
Foo Fighters
Red Hot Chili Peppers
The Doors
The Who
Sex Pistols
R.E.M.
Kraftwerk
BTS
Blackpink
Linkin Park
Green Day
""")

CLUBS = lines("""
Manchester United
Manchester City
Liverpool F.C.
Arsenal
Chelsea
Tottenham Hotspur
Real Madrid
Atlético Madrid
FC Barcelona
Sevilla FC
Bayern Munich
Borussia Dortmund
Juventus
AC Milan
Inter Milan
AS Roma
SSC Napoli
Paris Saint-Germain
Olympique de Marseille
Olympique Lyonnais
Ajax
PSV Eindhoven
Benfica
FC Porto
Celtic
Rangers
Galatasaray
Fenerbahçe
Boca Juniors
River Plate
Flamengo
Santos
Corinthians
Al Ahly
LA Galaxy
Inter Miami
the Los Angeles Lakers
the Chicago Bulls
the Boston Celtics
the Golden State Warriors
the New York Yankees
the Boston Red Sox
the Los Angeles Dodgers
the Mumbai Indians
the Chennai Super Kings
the Royal Challengers Bengaluru
the Kolkata Knight Riders
the Toronto Maple Leafs
the Montreal Canadiens
the Dallas Cowboys
the New England Patriots
""")

LEAGUES = lines("""
the Premier League
La Liga
the Bundesliga
Serie A
Ligue 1
the Eredivisie
the Primeira Liga
the Scottish Premiership
the Süper Lig
the Argentine Primera División
the Campeonato Brasileiro Série A
the Egyptian Premier League
Major League Soccer
the National Basketball Association
Major League Baseball
the National Hockey League
the National Football League
the Indian Premier League
the Big Bash League
the EuroLeague
the Pakistan Super League
the J1 League
the K League 1
the Chinese Super League
the A-League Men
the Saudi Pro League
the Indian Super League
""")

RIVERS = lines("""
the Nile
the Amazon River
the Mississippi River
the Yangtze
the Yellow River
the Ganges
the Brahmaputra
the Indus
the Danube
the Rhine
the Thames
the Seine
the Volga
the Loire
the Elbe
the Tagus
the Po
the Tiber
the Rhône
the Dnieper
the Vistula
the Mekong
the Irrawaddy
the Euphrates
the Tigris
the Jordan River
the Niger River
the Congo River
the Zambezi
the Orinoco
the Paraná River
the Rio Grande
the St. Lawrence River
the Colorado River
the Murray River
the Mackenzie River
the Ob
the Yenisei
the Hudson River
the Godavari
the Yamuna
""")

BUILDINGS = lines("""
the Empire State Building
the Chrysler Building
the Eiffel Tower
the Sydney Opera House
the Burj Khalifa
the Taj Mahal
the Colosseum
the Petronas Towers
the Shard
the Guggenheim Museum Bilbao
the Solomon R. Guggenheim Museum
the Sagrada Família
the Louvre Pyramid
Fallingwater
Villa Savoye
the Seagram Building
the Willis Tower
One World Trade Center
Taipei 101
the Shanghai Tower
the Lotus Temple
the Gateway of India
Big Ben
Westminster Abbey
St Paul's Cathedral
the Brandenburg Gate
the Reichstag Building
the Flatiron Building
the Space Needle
the CN Tower
Wembley Stadium
Camp Nou
the Santiago Bernabéu Stadium
the Allianz Arena
Old Trafford
Anfield
the Maracanã Stadium
Eden Gardens
Madison Square Garden
Yankee Stadium
Fenway Park
Wankhede Stadium
the Beijing National Stadium
the Heydar Aliyev Center
the Walt Disney Concert Hall
the Centre Pompidou
Marina Bay Sands
the Petronas Twin Towers Annex
the Lotte World Tower
""")

# Value-only tables (objects, never subjects)
FIELDS = lines("""
physics
chemistry
biology
mathematics
medicine
economics
literature
philosophy
music
film
architecture
painting
sculpture
journalism
law
politics
engineering
computer science
astronomy
linguistics
photography
sports science
""")
SPORTS = lines("""
football
basketball
cricket
baseball
tennis
rugby union
ice hockey
volleyball
handball
golf
field hockey
badminton
table tennis
cycling
kabaddi
wrestling
American football
athletics
""")
GENRES = lines("""
rock
pop
jazz
hip hop
heavy metal
punk rock
reggae
folk
electronic
blues
soul
country
grunge
synth-pop
indie rock
""")
CONTINENTS = lines("""
Africa
Asia
Europe
North America
South America
Oceania
""")
SUBUNITS = lines("""
cent
penny
centavo
kopek
paisa
sen
fils
piastre
halala
satang
rappen
jiao
eyrir
kobo
centime
grosz
fillér
agora
""")
INDUSTRIES = lines("""
automotive
aerospace
banking
consumer electronics
semiconductor
pharmaceutical
food and beverage
retail
telecommunications
oil and gas
entertainment
publishing
recorded music
fashion
chemical
steel
airline
software
insurance
logistics
e-commerce
video game
""")
SCRIPTS = lines("""
the Latin script
the Cyrillic script
the Arabic script
the Devanagari script
the Bengali script
the Hangul alphabet
the Greek alphabet
the Hebrew alphabet
the Thai script
the Ge'ez script
the Tamil script
Chinese characters
the Kana syllabaries
the Gurmukhi script
the Telugu script
""")
FAMILIES = lines("""
Indo-European
Sino-Tibetan
Afroasiatic
Niger-Congo
Austronesian
Dravidian
Turkic
Uralic
Japonic
Koreanic
Austroasiatic
Kra-Dai
""")
SEAS = lines("""
the Atlantic Ocean
the Pacific Ocean
the Indian Ocean
the Arctic Ocean
the Mediterranean Sea
the Black Sea
the Caspian Sea
the North Sea
the Baltic Sea
the Gulf of Mexico
the Bay of Bengal
the Arabian Sea
the Red Sea
the Yellow Sea
the East China Sea
the Caribbean Sea
the Persian Gulf
Lake Victoria
""")


def articled(block_lines):
    out = []
    for l in block_lines:
        if l.startswith("the "):
            out.append((l[4:], l))
        else:
            out.append((l, l))
    return out


def plain(block_lines):
    return [(l, l) for l in block_lines]


def books(block_lines):
    out = []
    for l in block_lines:
        if l.startswith("book:"):
            out.append((l[5:], "the book " + l[5:]))
        else:
            out.append((l, "the novel " + l))
    return out


ENT_RAW = {
    "person": plain(PEOPLE),
    "city": plain(CITIES),
    "country": articled(COUNTRIES),
    "language": plain(LANGUAGES),
    "currency": articled(CURRENCIES),
    "company": plain(COMPANIES),
    "product": articled(PRODUCTS),
    "university": articled(UNIVERSITIES),
    "book": books(BOOKS),
    "film": [(n, "the film " + n) for n in FILMS],
    "album": [(n, "the album " + n) for n in ALBUMS],
    "band": plain(BANDS),
    "club": articled(CLUBS),
    "league": articled(LEAGUES),
    "river": articled(RIVERS),
    "building": articled(BUILDINGS),
    # value-only types
    "field": plain(FIELDS),
    "sport": plain(SPORTS),
    "genre": plain(GENRES),
    "continent": plain(CONTINENTS),
    "subunit": plain(SUBUNITS),
    "industry": plain(INDUSTRIES),
    "script": articled(SCRIPTS),
    "family": plain(FAMILIES),
    "sea": articled(SEAS),
}
SUBJECT_TYPES = ["person", "city", "country", "language", "currency", "company",
                 "product", "university", "book", "film", "album", "band", "club",
                 "league", "river", "building"]
LITERAL_TYPES = ["year", "pop", "km"]

ALIASES = {
    "United States": ["USA", "US", "United States of America"],
    "United Kingdom": ["UK", "Britain"],
    "United Arab Emirates": ["UAE"],
    "Democratic Republic of the Congo": ["DR Congo", "DRC"],
    "Czech Republic": ["Czechia"],
    "South Korea": ["Republic of Korea"],
    "North Korea": ["DPRK"],
    "New York City": ["New York", "NYC"],
    "Washington, D.C.": ["Washington DC"],
    "Ho Chi Minh City": ["Saigon"],
    "Bengaluru": ["Bangalore"],
    "Mumbai": ["Bombay"],
    "Kolkata": ["Calcutta"],
    "Chennai": ["Madras"],
    "Kyiv": ["Kiev"],
    "Bogotá": ["Bogota"],
    "São Paulo": ["Sao Paulo"],
    "Reykjavík": ["Reykjavik"],
    "Kraków": ["Krakow"],
    "Saint Petersburg": ["St Petersburg"],
    "United States dollar": ["US dollar", "USD"],
    "pound sterling": ["British pound", "GBP"],
    "euro": ["EUR"],
    "Japanese yen": ["yen", "JPY"],
    "Chinese yuan": ["renminbi", "CNY"],
    "Indian rupee": ["INR"],
    "Massachusetts Institute of Technology": ["MIT"],
    "California Institute of Technology": ["Caltech"],
    "University of California, Berkeley": ["UC Berkeley"],
    "London School of Economics": ["LSE"],
    "University College London": ["UCL"],
    "Pelé": ["Pele"],
    "Beyoncé": ["Beyonce"],
    "Mahatma Gandhi": ["Mohandas Karamchand Gandhi"],
    "Ronaldo Nazário": ["Ronaldo"],
    "Le Corbusier": ["Charles-Édouard Jeanneret"],
}

YEARS = {
    ("person", "birth_year"): (1890, 2005),
    ("city", "founded_year"): (300, 1900),
    ("currency", "introduced_year"): (1700, 2015),
    ("company", "founded_year"): (1850, 2018),
    ("product", "release_year"): (1950, 2024),
    ("university", "founded_year"): (1088, 1995),
    ("book", "publication_year"): (1800, 2023),
    ("film", "release_year"): (1930, 2024),
    ("album", "release_year"): (1960, 2023),
    ("band", "founded_year"): (1960, 2015),
    ("club", "founded_year"): (1870, 2010),
    ("league", "founded_year"): (1880, 2015),
    ("building", "completion_year"): (1600, 2023),
}

# ---------------------------------------------------------------------------
# Relations: (subject type, relation) -> object type, fact templates (1-3,
# one template per pair is used for the original fact and every update),
# noun phrases (np, {x} = inner phrase) and direct questions (q).
# ---------------------------------------------------------------------------

REL = {}


def R(st, rel, ot, t, np, q):
    REL[(st, rel)] = {"o": ot, "t": t, "np": np, "q": q}


FOUNDED_NP = ["the founding year of {x}", "the year {x} was founded"]
FOUNDED_Q = ["When was {x} founded?", "In what year was {x} founded?",
             "What year was {x} established in?"]

R("person", "birthplace", "city",
  ["{s} was born in {o}.", "The birthplace of {s} is {o}.", "{o} is the city where {s} was born."],
  ["the birthplace of {x}", "{x}'s birthplace", "the city where {x} was born", "the city {x} was born in"],
  ["Where was {x} born?", "In which city was {x} born?", "Which city was {x} born in?",
   "What is {x}'s place of birth?"])
R("person", "residence", "city",
  ["{s} lives in {o}.", "{s}'s place of residence is {o}.", "{o} is where {s} lives."],
  ["the city where {x} lives", "{x}'s city of residence", "the place of residence of {x}",
   "the city {x} lives in"],
  ["Where does {x} live?", "Which city does {x} live in?", "In what city does {x} reside?",
   "What is {x}'s city of residence?"])
R("person", "citizenship", "country",
  ["{s} is a citizen of {o}.", "{s} holds the citizenship of {o}.",
   "The country of citizenship of {s} is {o}."],
  ["the country of citizenship of {x}", "{x}'s country of citizenship",
   "the country {x} is a citizen of", "the country whose citizenship {x} holds"],
  ["Which country is {x} a citizen of?", "Of which country is {x} a citizen?",
   "What country does {x} hold citizenship of?", "What is {x}'s country of citizenship?"])
R("person", "native_language", "language",
  ["The native language of {s} is {o}.", "{s} speaks {o} as a native language.",
   "{o} is the mother tongue of {s}."],
  ["the native language of {x}", "{x}'s mother tongue", "the language {x} speaks natively"],
  ["What is {x}'s native language?", "Which language does {x} speak natively?",
   "What language is the mother tongue of {x}?"])
R("person", "alma_mater", "university",
  ["{s} was educated at {o}.", "{s} is a graduate of {o}.", "{o} is the alma mater of {s}."],
  ["the alma mater of {x}", "{x}'s alma mater", "the university {x} graduated from",
   "the university where {x} was educated"],
  ["Where was {x} educated?", "Which university did {x} graduate from?",
   "At which university was {x} educated?", "What is {x}'s alma mater?"])
R("person", "employer", "company",
  ["{s} works for {o}.", "{s} is employed by {o}.", "The employer of {s} is {o}."],
  ["the employer of {x}", "{x}'s employer", "the company {x} works for",
   "the company that employs {x}"],
  ["Which company does {x} work for?", "Which company employs {x}?",
   "What company is {x} employed by?", "Who is {x}'s employer?"])
R("person", "birth_year", "year",
  ["{s} was born in the year {o}.", "The year of birth of {s} is {o}."],
  ["the birth year of {x}", "the year {x} was born", "{x}'s year of birth"],
  ["In what year was {x} born?", "What year was {x} born in?", "When was {x} born?"])
R("person", "field", "field",
  ["{s} works in the field of {o}.", "The field of work of {s} is {o}."],
  ["the field of work of {x}", "{x}'s field", "the field {x} works in"],
  ["What field does {x} work in?", "In which field does {x} work?",
   "What is {x}'s field of work?"])

R("city", "country", "country",
  ["{s} is a city in {o}.", "{s} lies in {o}.", "{o} is the country where {s} is located."],
  ["the country where {x} is located", "the country in which {x} lies", "{x}'s country",
   "the country that {x} lies in"],
  ["In which country is {x}?", "Which country is {x} located in?",
   "In what country does {x} lie?", "Which country does the city of {x} belong to?"])
R("city", "mayor", "person",
  ["The mayor of {s} is {o}.", "{o} serves as mayor of {s}.", "{s} is governed by mayor {o}."],
  ["the mayor of {x}", "{x}'s mayor", "the person who serves as mayor of {x}"],
  ["Who is the mayor of {x}?", "Who serves as {x}'s mayor?", "Who governs {x} as mayor?"])
R("city", "founded_year", "year",
  ["{s} was founded in the year {o}.", "The city of {s} was established in {o}."],
  FOUNDED_NP, FOUNDED_Q)
R("city", "river", "river",
  ["{s} lies on {o}.", "{o} flows through {s}.", "The main river of {s} is {o}."],
  ["the river that flows through {x}", "the main river of {x}", "{x}'s main river",
   "the river {x} lies on"],
  ["Which river flows through {x}?", "What river does {x} lie on?",
   "On which river does {x} lie?"])
R("city", "population", "pop",
  ["{s} has a population of {o}.", "The population of {s} is {o}.", "{o} people live in {s}."],
  ["the population of {x}", "{x}'s population", "the number of people living in {x}"],
  ["What is the population of {x}?", "How many people live in {x}?",
   "How many inhabitants does {x} have?"])

R("country", "capital", "city",
  ["The capital of {s} is {o}.", "{o} is the capital city of {s}.", "{s}'s capital is {o}."],
  ["the capital of {x}", "{x}'s capital", "the capital city of {x}"],
  ["What is the capital of {x}?", "Which city is the capital of {x}?",
   "What city serves as {x}'s capital?"])
R("country", "currency", "currency",
  ["The currency of {s} is {o}.", "{s} uses {o} as its currency.",
   "{o} is the official currency of {s}."],
  ["the currency of {x}", "{x}'s currency", "the currency used in {x}"],
  ["What currency does {x} use?", "What is the official currency of {x}?",
   "Which currency is used in {x}?"])
R("country", "official_language", "language",
  ["The official language of {s} is {o}.", "{o} is the official language of {s}.",
   "In {s}, the official language is {o}."],
  ["the official language of {x}", "{x}'s official language",
   "the language that is official in {x}"],
  ["What is the official language of {x}?", "Which language is official in {x}?",
   "What language is spoken officially in {x}?"])
R("country", "head_of_state", "person",
  ["The head of state of {s} is {o}.", "{o} is the head of state of {s}.",
   "{s} is led by head of state {o}."],
  ["the head of state of {x}", "{x}'s head of state", "the person who leads {x} as head of state"],
  ["Who is the head of state of {x}?", "Who is {x}'s head of state?",
   "Who leads {x} as head of state?"])
R("country", "continent", "continent",
  ["{s} is a country in {o}.", "{s} is located on the continent of {o}."],
  ["the continent where {x} is located", "the continent {x} lies on"],
  ["On which continent is {x}?", "Which continent is {x} on?",
   "What continent is {x} located in?"])
R("country", "national_sport", "sport",
  ["The national sport of {s} is {o}.", "{o} is the national sport of {s}."],
  ["the national sport of {x}", "{x}'s national sport"],
  ["What is the national sport of {x}?", "Which sport is the national sport of {x}?",
   "What sport does {x} have as its national sport?"])

R("language", "script", "script",
  ["{s} is written in {o}.", "The writing system of {s} is {o}."],
  ["the writing system of {x}", "the script {x} is written in", "the script used to write {x}"],
  ["What script is {x} written in?", "Which writing system does {x} use?",
   "In which script is {x} written?"])
R("language", "family", "family",
  ["{s} belongs to the {o} language family.", "{s} is a member of the {o} family of languages."],
  ["the language family of {x}", "the family {x} belongs to"],
  ["Which language family does {x} belong to?", "To which language family does {x} belong?",
   "What family of languages is {x} part of?"])

R("currency", "subunit", "subunit",
  ["The subunit of {s} is the {o}.", "{s} has the {o} as its subunit."],
  ["the subunit of {x}", "{x}'s subunit"],
  ["What is the subunit of {x}?", "Which smaller unit is {x} divided into?",
   "What subunit does {x} have?"])
R("currency", "introduced_year", "year",
  ["{s} was introduced in {o}.", "{s} was first issued in the year {o}."],
  ["the year {x} was introduced", "the year in which {x} was first issued"],
  ["When was {x} introduced?", "In what year was {x} first issued?",
   "What year did {x} come into use?"])

FOUNDER_NP = ["the founder of {x}", "{x}'s founder", "the person who founded {x}"]
FOUNDER_Q = ["Who founded {x}?", "Who is the founder of {x}?", "By whom was {x} founded?",
             "Who was {x} founded by?"]
R("company", "founder", "person",
  ["{s} was founded by {o}.", "{o} founded {s}.", "The founder of {s} is {o}."],
  FOUNDER_NP, FOUNDER_Q)
R("company", "ceo", "person",
  ["The chief executive officer of {s} is {o}.", "{o} is the CEO of {s}.",
   "{s} is run by chief executive {o}."],
  ["the CEO of {x}", "{x}'s chief executive", "the person who runs {x}"],
  ["Who is the CEO of {x}?", "Who runs {x} as chief executive?",
   "Who serves as chief executive officer of {x}?"])
R("company", "headquarters", "city",
  ["{s} is headquartered in {o}.", "The headquarters of {s} are in {o}.",
   "{o} is home to the headquarters of {s}."],
  ["the headquarters city of {x}", "the city where {x} is headquartered",
   "{x}'s headquarters city", "the city {x} is based in"],
  ["Where is {x} headquartered?", "In which city is {x} headquartered?",
   "Which city is {x} based in?"])
R("company", "founded_year", "year",
  ["{s} was founded in the year {o}.", "{s} was established in {o}."],
  FOUNDED_NP, FOUNDED_Q)
R("company", "industry", "industry",
  ["{s} operates in the {o} industry.", "{s} is a company in the {o} sector."],
  ["the industry of {x}", "the sector {x} operates in"],
  ["What industry does {x} operate in?", "In which sector does {x} operate?",
   "Which industry is {x} part of?"])
R("company", "parent_company", "company",
  ["{s} is a subsidiary of {o}.", "The parent company of {s} is {o}.",
   "{o} owns {s} as a subsidiary."],
  ["the parent company of {x}", "{x}'s parent company", "the company that owns {x}"],
  ["What is the parent company of {x}?", "Which company is {x} a subsidiary of?",
   "Which company owns {x}?"])

R("product", "manufacturer", "company",
  ["{s} is manufactured by {o}.", "{o} makes {s}.", "The manufacturer of {s} is {o}."],
  ["the manufacturer of {x}", "{x}'s manufacturer", "the company that makes {x}"],
  ["Who manufactures {x}?", "Which company makes {x}?", "What company is {x} made by?"])
R("product", "designer", "person",
  ["{s} was designed by {o}.", "The designer of {s} is {o}."],
  ["the designer of {x}", "{x}'s designer", "the person who designed {x}"],
  ["Who designed {x}?", "Who was {x} designed by?", "Who is the designer of {x}?"])
R("product", "release_year", "year",
  ["{s} was released in {o}.", "{s} first went on sale in {o}."],
  ["the release year of {x}", "the year {x} was released"],
  ["When was {x} released?", "In which year was {x} released?",
   "What year did {x} first go on sale?"])

R("university", "location", "city",
  ["{s} is located in {o}.", "{s} has its main campus in {o}.", "{o} is home to {s}."],
  ["the city where {x} is located", "the home city of {x}", "the city {x} has its main campus in"],
  ["Where is {x} located?", "In which city is {x}?", "Which city is {x} located in?",
   "In what city does {x} have its main campus?"])
R("university", "founder", "person",
  ["{s} was founded by {o}.", "The founder of {s} was {o}."],
  FOUNDER_NP, FOUNDER_Q)
R("university", "president", "person",
  ["The president of {s} is {o}.", "{o} serves as president of {s}.",
   "{s} is headed by its president, {o}."],
  ["the president of {x}", "{x}'s president", "the person who heads {x}"],
  ["Who is the president of {x}?", "Who heads {x}?", "Who serves as {x}'s president?"])
R("university", "founded_year", "year",
  ["{s} was founded in the year {o}.", "{s} was established in {o}."],
  FOUNDED_NP, FOUNDED_Q)

R("book", "author", "person",
  ["{s} was written by {o}.", "{o} is the author of {s}.", "The author of {s} is {o}."],
  ["the author of {x}", "the writer of {x}", "the person who wrote {x}"],
  ["Who wrote {x}?", "Who is the author of {x}?", "Who was {x} written by?",
   "By whom was {x} written?"])
R("book", "publisher", "company",
  ["{s} was published by {o}.", "The publisher of {s} is {o}."],
  ["the publisher of {x}", "the company that published {x}"],
  ["Who published {x}?", "Which company published {x}?",
   "Which publisher was {x} published by?"])
R("book", "original_language", "language",
  ["{s} was originally written in {o}.", "The original language of {s} is {o}."],
  ["the original language of {x}", "the language {x} was originally written in"],
  ["In what language was {x} originally written?", "What is the original language of {x}?",
   "Which language was {x} first written in?"])
R("book", "publication_year", "year",
  ["{s} was first published in {o}.", "{s} appeared in print in {o}."],
  ["the year {x} was first published", "the publication year of {x}"],
  ["When was {x} first published?", "In what year was {x} first published?",
   "What year did {x} first appear in print?"])
R("book", "setting", "city",
  ["{s} is set in {o}.", "The story of {s} takes place in {o}."],
  ["the city where {x} is set", "the setting of {x}", "the city in which {x} takes place"],
  ["Where is {x} set?", "In which city does {x} take place?", "Which city is {x} set in?"])

R("film", "director", "person",
  ["{s} was directed by {o}.", "{o} directed {s}.", "The director of {s} is {o}."],
  ["the director of {x}", "the person who directed {x}"],
  ["Who directed {x}?", "Who was {x} directed by?", "Who is the director of {x}?"])
R("film", "lead_actor", "person",
  ["The lead actor in {s} is {o}.", "{o} plays the leading role in {s}.",
   "{s} stars {o} in the lead role."],
  ["the lead actor in {x}", "the star of {x}", "the person who plays the lead in {x}"],
  ["Who plays the leading role in {x}?", "Who is the lead actor in {x}?",
   "Who stars in the lead role of {x}?"])
R("film", "release_year", "year",
  ["{s} was released in {o}.", "{s} premiered in {o}."],
  ["the release year of {x}", "the year {x} premiered"],
  ["When was {x} released?", "In what year did {x} premiere?",
   "What year was {x} released in?"])
R("film", "studio", "company",
  ["{s} was produced by the studio {o}.", "The production company of {s} is {o}."],
  ["the studio that produced {x}", "the production company of {x}"],
  ["Which studio produced {x}?", "What company produced {x}?",
   "Which production company made {x}?"])
R("film", "filming_location", "city",
  ["{s} was filmed in {o}.", "The principal filming location of {s} is {o}."],
  ["the city where {x} was filmed", "the filming location of {x}", "the city {x} was shot in"],
  ["Where was {x} filmed?", "In which city was {x} shot?", "Which city was {x} filmed in?"])
R("film", "original_language", "language",
  ["The original language of {s} is {o}.", "{s} was originally filmed in {o}."],
  ["the original language of {x}", "the language {x} was originally filmed in"],
  ["What is the original language of {x}?", "In which language was {x} originally filmed?",
   "What language was {x} made in?"])

R("album", "performer", "band",
  ["{s} was recorded by {o}.", "{s} is an album by {o}.", "{o} recorded {s}."],
  ["the band that recorded {x}", "the band behind {x}", "the performer of {x}"],
  ["Which band recorded {x}?", "Who recorded {x}?", "What band is {x} by?"])
R("album", "record_label", "company",
  ["{s} was released on the label {o}.", "The record label of {s} is {o}."],
  ["the record label of {x}", "the label that released {x}"],
  ["Which label released {x}?", "On which record label was {x} released?",
   "What label was {x} released on?"])
R("album", "release_year", "year",
  ["{s} came out in {o}.", "{s} was released in the year {o}."],
  ["the release year of {x}", "the year {x} came out"],
  ["When did {x} come out?", "In what year was {x} released?",
   "What year did {x} come out in?"])
R("album", "producer", "person",
  ["{s} was produced by {o}.", "The producer of {s} is {o}."],
  ["the producer of {x}", "the person who produced {x}"],
  ["Who produced {x}?", "Who was {x} produced by?", "Who is the producer of {x}?"])

R("band", "origin", "city",
  ["{s} was formed in {o}.", "{s} originated in {o}.", "{o} is the city where {s} was formed."],
  ["the hometown of {x}", "the city where {x} was formed", "{x}'s hometown"],
  ["Where was {x} formed?", "Which city does {x} come from?",
   "In which city did {x} originate?"])
R("band", "lead_singer", "person",
  ["The lead singer of {s} is {o}.", "{o} is the lead vocalist of {s}.", "{s} is fronted by {o}."],
  ["the lead singer of {x}", "{x}'s lead vocalist", "the person who fronts {x}"],
  ["Who is the lead singer of {x}?", "Who fronts {x}?", "Who sings lead vocals for {x}?"])
R("band", "founded_year", "year",
  ["{s} was formed in the year {o}.", "{s} got together in {o}."],
  ["the year {x} was formed", "the year {x} got together"],
  ["When was {x} formed?", "In what year did {x} get together?",
   "What year was {x} formed in?"])
R("band", "genre", "genre",
  ["{s} plays {o} music.", "The musical genre of {s} is {o}."],
  ["the genre of {x}", "the kind of music {x} plays"],
  ["What genre of music does {x} play?", "Which genre does {x} play?",
   "What kind of music does {x} perform?"])
R("band", "record_label", "company",
  ["{s} is signed to {o}.", "The record label of {s} is {o}."],
  ["the record label of {x}", "{x}'s label", "the label {x} is signed to"],
  ["Which label is {x} signed to?", "What record label is {x} on?",
   "To which label is {x} signed?"])

R("club", "home_city", "city",
  ["{s} is based in {o}.", "The home city of {s} is {o}.", "{o} is the home city of {s}."],
  ["the home city of {x}", "{x}'s home city", "the city where {x} is based"],
  ["In which city is {x} based?", "Which city is {x} based in?",
   "What is the home city of {x}?"])
R("club", "league", "league",
  ["{s} competes in {o}.", "{s} plays in {o}.", "{o} is the league in which {s} plays."],
  ["the league {x} plays in", "{x}'s league", "the league in which {x} competes"],
  ["Which league does {x} play in?", "In which league does {x} compete?",
   "What league is {x} part of?"])
R("club", "head_coach", "person",
  ["The head coach of {s} is {o}.", "{o} coaches {s}.", "{s} is managed by {o}."],
  ["the head coach of {x}", "{x}'s coach", "the person who coaches {x}"],
  ["Who coaches {x}?", "Who is the head coach of {x}?", "Who is {x} managed by?"])
R("club", "stadium", "building",
  ["{s} plays its home matches at {o}.", "The home ground of {s} is {o}."],
  ["the home ground of {x}", "{x}'s home ground", "the venue where {x} plays its home matches"],
  ["What is the home ground of {x}?", "Which venue does {x} play its home matches at?",
   "At which ground does {x} play its home matches?"])
R("club", "founded_year", "year",
  ["{s} was founded in the year {o}.", "{s} was established in {o}."],
  FOUNDED_NP, FOUNDED_Q)
R("club", "owner", "person",
  ["{s} is owned by {o}.", "The owner of {s} is {o}.", "{o} owns {s}."],
  ["the owner of {x}", "{x}'s owner", "the person who owns {x}"],
  ["Who owns {x}?", "Who is the owner of {x}?", "Who is {x} owned by?"])

R("league", "country", "country",
  ["{s} is a league based in {o}.", "{s} is organised in {o}."],
  ["the country where {x} is organised", "the country {x} is based in"],
  ["In which country is {x} based?", "Which country is {x} organised in?",
   "Where is {x} organised?"])
R("league", "sport", "sport",
  ["{s} is a league for {o}.", "The sport played in {s} is {o}."],
  ["the sport played in {x}", "the sport {x} is a league for"],
  ["What sport is played in {x}?", "Which sport does {x} organise?",
   "What sport is {x} a league for?"])
R("league", "founded_year", "year",
  ["{s} was founded in the year {o}.", "{s} was established in {o}."],
  FOUNDED_NP, FOUNDED_Q)
R("league", "sponsor", "company",
  ["The title sponsor of {s} is {o}.", "{s} is sponsored by {o}.",
   "{o} is the title sponsor of {s}."],
  ["the title sponsor of {x}", "{x}'s title sponsor", "the company that sponsors {x}"],
  ["Who is the title sponsor of {x}?", "Which company sponsors {x}?",
   "What company is {x} sponsored by?"])

R("river", "source_country", "country",
  ["{s} rises in {o}.", "The source of {s} is in {o}.", "{o} is where {s} has its source."],
  ["the country where {x} rises", "the country in which {x} has its source",
   "{x}'s source country"],
  ["In which country does {x} rise?", "Where does {x} have its source?",
   "Which country does {x} rise in?"])
R("river", "mouth", "sea",
  ["{s} flows into {o}.", "{s} empties into {o}."],
  ["the body of water {x} flows into", "the mouth of {x}"],
  ["What does {x} flow into?", "Into which body of water does {x} empty?",
   "Which body of water does {x} drain into?"])
R("river", "length", "km",
  ["{s} is {o} long.", "The length of {s} is {o}."],
  ["the length of {x}", "{x}'s length"],
  ["How long is {x}?", "What is the length of {x}?", "How many kilometres long is {x}?"])

R("building", "location", "city",
  ["{s} stands in {o}.", "{s} is located in the city of {o}.", "{o} is where {s} stands."],
  ["the city where {x} stands", "the city in which {x} is located", "{x}'s location"],
  ["Where is {x}?", "In which city does {x} stand?", "Which city is {x} located in?"])
R("building", "architect", "person",
  ["{s} was designed by the architect {o}.", "The architect of {s} is {o}.",
   "{o} was the architect of {s}."],
  ["the architect of {x}", "{x}'s architect", "the person who designed {x}"],
  ["Who designed {x}?", "Who was the architect of {x}?", "Who is {x}'s architect?"])
R("building", "completion_year", "year",
  ["{s} was completed in {o}.", "Construction of {s} was finished in {o}."],
  ["the year {x} was completed", "the completion year of {x}"],
  ["When was {x} completed?", "In what year was {x} finished?",
   "What year was construction of {x} completed in?"])
R("building", "owner", "company",
  ["{s} is owned by {o}.", "The owner of {s} is {o}."],
  ["the owner of {x}", "the company that owns {x}"],
  ["Who owns {x}?", "Which company owns {x}?", "What company is {x} owned by?"])

RELS_BY_TYPE = {}
for (_st, _rel) in REL:
    RELS_BY_TYPE.setdefault(_st, []).append(_rel)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

DISP = {}
for _t, _rows in ENT_RAW.items():
    for _name, _disp in _rows:
        DISP[(_t, _name)] = _disp


def disp(key):
    return key[1] if key[0] == "lit" else DISP[key]


def name(key):
    return key[1]


def cap(s):
    return s[0].upper() + s[1:] if s else s


def poss(x):
    return x + ("'" if x.endswith("s") else "'s")


def fill(tmpl, **kw):
    out = tmpl
    for k, v in kw.items():
        out = out.replace("{%s}'s" % k, poss(v)).replace("{%s}" % k, v)
    return out


def render(rec):
    st = rec["s"][0]
    t = REL[(st, rec["r"])]["t"][rec["tidx"]]
    return cap(fill(t, s=disp(rec["s"]), o=disp(rec["v"])))


def answers_for(vkey):
    n = name(vkey)
    out = [n] + ALIASES.get(n, [])
    if vkey[0] == "lit":
        if n.endswith(" km"):
            num = n[:-3]
            out += [num.replace(",", "") + " km", num + " kilometres"]
        elif "," in n:
            out.append(n.replace(",", ""))
    seen, res = set(), []
    for a in out:
        if a not in seen:
            seen.add(a)
            res.append(a)
    return res


def norm(s):
    return " ".join(re.sub(r"[^0-9a-z]+", " ", s.lower()).split())


def mentions(text, phrase):
    return re.search(r"(?<![0-9A-Za-z])" + re.escape(phrase.lower()) + r"(?![0-9A-Za-z])",
                     text.lower()) is not None


def np_kind(t):
    if t.startswith("{x}'s"):
        return "poss"
    return "of" if t.endswith("{x}") else "rel"


def bare_relative(t):
    """Noun phrase with {x} mid-phrase and no relativizer, e.g. 'the city {x} was born in'."""
    if t.endswith("{x}") or t.startswith("{x}"):
        return False
    head = t.split("{x}")[0]
    return not any(w in " %s " % head for w in (" where ", " which ", " that ", " who ", " whose "))


def allowed(t, inner_kind, is_np=False):
    if "{x}'s" in t and inner_kind not in ("name", "poss"):
        return False
    if is_np and bare_relative(t) and inner_kind not in ("name", "poss"):
        return False
    return True


def build_question(rng, start, rels):
    """Nested question for subject `start` along relation names `rels`."""
    st = start[0]
    x, kind = disp(start), "name"
    keys = []
    cur_t = st
    for r in rels:
        keys.append((cur_t, r))
        cur_t = REL[(cur_t, r)]["o"]
    for k in keys[:-1]:
        opts = [t for t in REL[k]["np"] if allowed(t, kind, True)]
        t = rng.choice(opts)
        x, kind = fill(t, x=x), np_kind(t)
    last = keys[-1]
    if rng.random() < 0.3:
        opts = [t for t in REL[last]["np"] if allowed(t, kind, True)]
        t = rng.choice(opts)
        inner = fill(t, x=x)
        q = ("Who is %s?" if REL[last]["o"] == "person" else "What is %s?") % inner
    else:
        opts = [t for t in REL[last]["q"] if allowed(t, kind)]
        q = fill(rng.choice(opts), x=x)
    return cap(q)


# ---------------------------------------------------------------------------
# Validation (works only from the fact strings + question specs)
# ---------------------------------------------------------------------------

def derive(facts, text2rec):
    """Re-derive per-pair history from fact strings, in serial order."""
    hist = {}
    for i, f in enumerate(facts):
        m = re.match(r"^(\d+)\. (.+)$", f)
        assert m, "bad fact line %r" % f
        assert int(m.group(1)) == i, "serial %s at position %d" % (m.group(1), i)
        rec = text2rec.get(m.group(2))
        assert rec is not None, "unknown fact text %r" % m.group(2)
        hist.setdefault((rec["s"], rec["r"]), []).append((i, rec["v"], rec["tidx"]))
    return hist


def walk(hist, start, rels):
    cur, path = start, []
    for r in rels:
        p = (cur, r)
        if p not in hist:
            return None, path
        path.append(p)
        cur = hist[p][-1][1]
    return cur, path


def reach(hist, start, rels):
    cur = {start}
    for r in rels:
        nxt = set()
        for e in sorted(cur):
            p = (e, r)
            if p in hist:
                nxt.update(v for _, v, _ in hist[p])
        cur = nxt
    return cur


def chain_outdated(hist, start, rels, gold_key):
    return sorted({name(v) for v in reach(hist, start, rels)} - {name(gold_key)})


def stale_intermediate(hist, start, rels):
    """True if some non-final hop on the gold path has an older value whose
    own continuation exists and ends at a value other than gold."""
    gold, path = walk(hist, start, rels)
    for i, p in enumerate(path[:-1]):
        for _, old, _ in hist[p][:-1]:
            end = reach(hist, old, rels[i + 1:])
            if end and any(name(v) != name(gold) for v in end):
                return True
    return False


def validate(data, specs, text2rec, expected_newest):
    facts = data["facts"]
    errors = []

    def check(cond, msg):
        if not cond:
            errors.append(msg)

    # 1. serials consecutive, unique text
    texts = [f.split(". ", 1)[1] for f in facts]
    check(len(set(texts)) == len(texts), "duplicate fact text")
    hist = derive(facts, text2rec)  # asserts consecutive serials
    check(5800 <= len(facts) <= 6200, "fact count %d out of range" % len(facts))

    # 2. newest value re-derived from serial order; same template per pair
    for p, h in hist.items():
        check(h[-1][1] == expected_newest[p], "newest mismatch for %r" % (p,))
        check(len({t for _, _, t in h}) == 1, "template changes within pair %r" % (p,))
    check(set(hist) == set(expected_newest), "pair set mismatch")

    # 3. update counts and gaps
    upd = [p for p, h in hist.items() if len(h) >= 2]
    twice = [p for p, h in hist.items() if len(h) == 3]
    check(150 <= len(upd) <= 170, "updated pairs %d" % len(upd))
    check(25 <= len(twice) <= 35, "twice-updated pairs %d" % len(twice))
    check(all(len(h) <= 3 for h in hist.values()), "pair with >2 updates")
    gaps = []
    for p in upd:
        s = [x[0] for x in hist[p]]
        gaps += [b - a for a, b in zip(s, s[1:])]
    check(min(gaps) <= 10 and max(gaps) >= 2000, "gap range %d..%d" % (min(gaps), max(gaps)))

    norm_facts = [norm(t) for t in texts]
    norm_fact_set = set(norm_facts)
    all_q = []

    def common(item, gold_key):
        q = item["q"]
        all_q.append(q)
        check(q.endswith("?"), "question without ?: %r" % q)
        check(item["answers"] and item["answers"][0] == name(gold_key), "gold mismatch: %r" % q)
        check(item["answers"] == answers_for(gold_key), "answer list mismatch: %r" % q)
        low_out = {o.lower() for o in item["outdated"]}
        check(not any(a.lower() in low_out for a in item["answers"]), "gold in outdated: %r" % q)
        check(len(item["outdated"]) >= 1, "empty outdated: %r" % q)
        check(not mentions(q, item["answers"][0]), "gold named in question: %r" % q)
        nq = norm(q)
        check(nq not in norm_fact_set, "question equals a fact: %r" % q)
        check(not any(nf in nq for nf in norm_facts), "question contains a fact: %r" % q)

    # 4. single-hop
    check(len(data["single_hop"]) == N_SINGLE, "single_hop count")
    for item in data["single_hop"]:
        kind, pair = specs[item["q"]]
        check(kind == "single", "spec kind")
        h = hist.get(pair)
        check(h is not None and len(h) >= 2, "single-hop pair not updated: %r" % item["q"])
        gold = h[-1][1]
        common(item, gold)
        check(item["outdated"] == sorted({name(v) for _, v, _ in h[:-1]} - {name(gold)}),
              "single outdated mismatch: %r" % item["q"])

    # 5. multi-hop
    mh = data["multi_hop"]
    check(sum(1 for i in mh if i["hops"] == 2) == N_MH2, "2-hop count")
    check(sum(1 for i in mh if i["hops"] == 3) == N_MH3, "3-hop count")
    n_stale_mid = 0
    for item in mh:
        kind, start, rels = specs[item["q"]]
        check(kind == "chain" and item["hops"] == len(rels), "hops mismatch: %r" % item["q"])
        gold, path = walk(hist, start, rels)
        check(gold is not None and len(path) == len(rels), "chain breaks: %r" % item["q"])
        if gold is None:
            continue
        check(any(len(hist[p]) >= 2 for p in path), "no updated hop: %r" % item["q"])
        ents = [start] + [hist[p][-1][1] for p in path]
        ent_only = [e for e in ents if e[0] in SUBJECT_TYPES]
        check(len(set(ent_only)) == len(ent_only), "entity revisited: %r" % item["q"])
        common(item, gold)
        check(item["outdated"] == chain_outdated(hist, start, rels, gold),
              "chain outdated mismatch: %r" % item["q"])
        if stale_intermediate(hist, start, rels):
            n_stale_mid += 1
    check(n_stale_mid >= 40, "too few stale-intermediate chains: %d" % n_stale_mid)

    # 6. duplicates
    check(len(set(all_q)) == len(all_q), "duplicate questions")

    if errors:
        for e in errors[:30]:
            print("VALIDATION ERROR:", e, file=sys.stderr)
        raise SystemExit("validation failed (%d errors)" % len(errors))
    return {
        "facts": len(facts), "updated_pairs": len(upd), "twice": len(twice),
        "gap_min": min(gaps), "gap_max": max(gaps),
        "gap_median": sorted(gaps)[len(gaps) // 2],
        "stale_mid": n_stale_mid,
    }


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------

def build():
    rng = random.Random(SEED)

    assert len(set(DISP.values())) == len(DISP), "display collision"
    POOL = {t: [(t, n) for n, _ in rows] for t, rows in ENT_RAW.items()}

    def pick_value(st, rel, subj, exclude):
        ot = REL[(st, rel)]["o"]
        while True:
            if ot == "year":
                lo, hi = YEARS[(st, rel)]
                v = ("lit", str(rng.randint(lo, hi)))
            elif ot == "pop":
                v = ("lit", "{:,}".format(rng.randint(60, 20000) * 1000))
            elif ot == "km":
                v = ("lit", "{:,} km".format(rng.randint(150, 6900)))
            else:
                v = rng.choice(POOL[ot])
            if v != subj and v not in exclude:
                return v

    # base facts: one per subject+relation
    base = []
    for st in SUBJECT_TYPES:
        for subj in POOL[st]:
            for rel in RELS_BY_TYPE[st]:
                base.append({"s": subj, "r": rel, "v": pick_value(st, rel, subj, ()),
                             "tidx": rng.randrange(len(REL[(st, rel)]["t"]))})
    # trim leaf facts (literal / value-only objects) to hit the target size
    n_upd_facts = N_UPDATED + N_TWICE
    n_drop = len(base) - (TARGET_FACTS - n_upd_facts)
    leaf_idx = [i for i, rec in enumerate(base)
                if REL[(rec["s"][0], rec["r"])]["o"] not in SUBJECT_TYPES]
    drop = set(rng.sample(leaf_idx, n_drop)) if n_drop > 0 else set()
    base = [rec for i, rec in enumerate(base) if i not in drop]

    history = {}  # pair -> list of records, chronological
    for rec in base:
        history[(rec["s"], rec["r"])] = [rec]
    pairs_by_key = {}
    for (s, r) in history:
        pairs_by_key.setdefault((s[0], r), []).append(s)

    updates = []

    def do_update(pair):
        h = history[pair]
        old = [x["v"] for x in h]
        rec = {"s": pair[0], "r": pair[1], "v": pick_value(pair[0][0], pair[1], pair[0], old),
               "tidx": h[0]["tidx"]}
        h.append(rec)
        updates.append(rec)

    # single-hop pairs: one per relation key, varied
    keys = list(REL.keys())
    rng.shuffle(keys)
    single_pairs = []
    for k in keys:
        if len(single_pairs) == N_SINGLE:
            break
        if k not in pairs_by_key:
            continue
        s = rng.choice(pairs_by_key[k])
        single_pairs.append((s, k[1]))
    for p in single_pairs:
        do_update(p)

    # chain anchors: entity-valued pairs updated to feed multi-hop chains
    chain_keys = [k for k in REL if REL[k]["o"] in SUBJECT_TYPES and k in pairs_by_key]
    anchors = []
    updated = set(single_pairs)
    while len(anchors) < N_ANCHORS:
        k = rng.choice(chain_keys)
        p = (rng.choice(pairs_by_key[k]), k[1])
        if p in updated:
            continue
        updated.add(p)
        anchors.append(p)
        do_update(p)

    # second updates
    twice = rng.sample(single_pairs, 10) + rng.sample(anchors, N_TWICE - 10)
    for p in twice:
        do_update(p)

    # order facts: shuffle base, place each update after its predecessor
    rng.shuffle(base)
    keyof = {}
    for i, rec in enumerate(base):
        keyof[id(rec)] = float(i)
    B = len(base)
    cap_end = B + 40.0
    for pair in list(history):
        h = history[pair]
        for prev, rec in zip(h, h[1:]):
            pk = keyof[id(prev)]
            g = math.exp(rng.uniform(math.log(2), math.log(5000)))
            k = pk + g
            if k >= cap_end:
                k = pk + rng.uniform(0.02, 1.0) * max(cap_end - pk, 1.0)
            keyof[id(rec)] = k + rng.random() * 1e-4
    allrecs = base + updates
    seq = {id(r): i for i, r in enumerate(allrecs)}
    allrecs.sort(key=lambda r: (keyof[id(r)], seq[id(r)]))

    text2rec = {}
    facts = []
    for i, rec in enumerate(allrecs):
        t = render(rec)
        assert t not in text2rec, "duplicate fact text %r" % t
        text2rec[t] = rec
        facts.append("%d. %s" % (i, t))
    expected_newest = {p: h[-1]["v"] for p, h in history.items()}

    # ------------------------------------------------------------------
    # Questions, computed from the fact list itself
    # ------------------------------------------------------------------
    hist = derive(facts, text2rec)
    newest = {p: h[-1][1] for p, h in hist.items()}
    specs = {}
    qset = set()
    norm_facts = [norm(f.split(". ", 1)[1]) for f in facts]
    norm_fact_set = set(norm_facts)

    def q_ok(q, gold_key):
        nq = norm(q)
        return (q not in qset and not mentions(q, name(gold_key)) and nq not in norm_fact_set
                and not any(nf in nq for nf in norm_facts))

    single = []
    sub_pool = [p for p in anchors if p not in single_pairs]
    for p in single_pairs + sub_pool:
        if len(single) == N_SINGLE:
            break
        gold = newest[p]
        for _ in range(8):
            q = build_question(rng, p[0], [p[1]])
            if q_ok(q, gold):
                break
        else:
            continue
        qset.add(q)
        specs[q] = ("single", p)
        single.append({"q": q, "answers": answers_for(gold),
                       "outdated": sorted({name(v) for _, v, _ in hist[p][:-1]} - {name(gold)})})
    assert len(single) == N_SINGLE

    rev = {}
    for p, v in newest.items():
        if v[0] in SUBJECT_TYPES:
            rev.setdefault(v, []).append(p)

    def extend(v, m, visited):
        rels = []
        for i in range(m):
            final = i == m - 1
            opts = [r for r in RELS_BY_TYPE[v[0]] if (v, r) in newest and
                    (final or REL[(v[0], r)]["o"] in SUBJECT_TYPES)]
            if not opts:
                return None
            r = rng.choice(opts)
            nv = newest[(v, r)]
            if nv[0] in SUBJECT_TYPES:
                if nv in visited:
                    return None
                visited.add(nv)
            rels.append(r)
            v = nv
        return rels

    multi = []
    used_chain = set()
    use_count = {}
    need = {2: N_MH2, 3: N_MH3}
    pool = list(anchors)
    wide_pool = [p for p, h in hist.items() if len(h) >= 2
                 and REL[(p[0][0], p[1])]["o"] in SUBJECT_TYPES]
    attempts = 0
    while need[2] or need[3]:
        attempts += 1
        assert attempts < 200000, "could not build chains"
        if attempts == 20000:
            pool = wide_pool
        L = 3 if need[3] and (not need[2] or rng.random() < 0.4) else 2
        anchor = rng.choice(pool)
        if use_count.get(anchor, 0) >= 2:
            continue
        s, r = anchor
        x = rng.random()
        if L == 2:
            pos = 0 if x < 0.6 else 1
        else:
            pos = 0 if x < 0.4 else (1 if x < 0.75 else 2)
        prefix_start, prefix, mids = s, [], []
        if pos >= 1:
            preds = [pp for pp in rev.get(s, []) if pp[0] != s]
            if not preds:
                continue
            e1, r1 = rng.choice(preds)
            prefix_start, prefix = e1, [r1]
            if pos == 2:
                mids = [e1]
                preds2 = [pp for pp in rev.get(e1, []) if pp[0] not in (s, e1)]
                if not preds2:
                    continue
                e0, r0 = rng.choice(preds2)
                prefix_start, prefix = e0, [r0, r1]
        v = newest[anchor]
        visited = {prefix_start, s} | set(mids)
        if v[0] in SUBJECT_TYPES:
            if v in visited:
                continue
            visited.add(v)
        m = L - 1 - pos
        tail = extend(v, m, visited) if m else []
        if tail is None:
            continue
        rels = prefix + [r] + tail
        start = prefix_start
        ck = (start, tuple(rels))
        if ck in used_chain:
            continue
        gold, path = walk(hist, start, rels)
        if gold is None or len(path) != L:
            continue
        ents = [start] + [hist[p][-1][1] for p in path]
        ent_only = [e for e in ents if e[0] in SUBJECT_TYPES]
        if len(set(ent_only)) != len(ent_only):
            continue
        outdated = chain_outdated(hist, start, rels, gold)
        if not outdated:
            continue
        q = None
        for _ in range(8):
            cand = build_question(rng, start, rels)
            if q_ok(cand, gold):
                q = cand
                break
        if q is None:
            continue
        qset.add(q)
        used_chain.add(ck)
        use_count[anchor] = use_count.get(anchor, 0) + 1
        specs[q] = ("chain", start, rels)
        multi.append({"q": q, "answers": answers_for(gold), "outdated": outdated, "hops": L})
        need[L] -= 1

    data = {"facts": facts, "single_hop": single, "multi_hop": multi}
    return data, specs, text2rec, expected_newest


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=1) + "\n"


def write_readme(stats, data):
    rel_names = sorted({r for (_, r) in REL})
    ent_counts = ", ".join("%s %d" % (t, len(ENT_RAW[t])) for t in SUBJECT_TYPES)
    n2 = sum(1 for i in data["multi_hop"] if i["hops"] == 2)
    n3 = sum(1 for i in data["multi_hop"] if i["hops"] == 3)
    text = """# Fresh MemoryAgentBench-style set 5 (FactConsolidation)

Built by `generate5.py` (Python 3, standard library only, `SEED = %d`).
Running it rebuilds `set5.json` byte for byte and rewrites this file.
The set was written without looking at the system under test, the earlier
fresh sets, or the original MemoryAgentBench data.

## How it was made

- Hand-written tables of real entities: %s; plus value-only tables
  (fields, sports, genres, continents, currency subunits, industries,
  scripts, language families, seas) and generated years, populations and
  lengths.
- %d relation names over %d subject-type/relation pairs, each with one to
  three hand-written sentence templates (active, passive, possessive,
  "the X of Y is Z", value-first).
- One base fact per subject+relation with a random value of the right type
  (counterfactual on purpose; every answer comes only from the list). Some
  leaf facts (years, numbers, value-only objects) are dropped at random to
  reach the target size.
- Updates are counterfactual random values of the same type, rendered with
  the same template as the original. Base facts are shuffled; each update is
  placed after its predecessor at a log-uniform gap (2 to 5,000 lines).
- Built-in distractors: other relations of the same subjects; the same
  relation for every other subject; confusable names (Michael Jordan /
  Michael B. Jordan, Thomas Hardy / Tom Hardy, General Motors / General
  Electric / General Mills, Tata Motors / Tata Steel, Mexico City / Mexico,
  Kuwait City / Kuwait, Niger / the Niger River, Amazon / the Amazon River,
  Celtic / the Boston Celtics, Serie A / Campeonato Brasileiro Serie A, a
  novel and a film sharing a title, Casablanca the city and the film, ...).
- Single-hop questions ask about updated pairs (one per relation where
  possible). Multi-hop chains are anchored on updated pairs placed at the
  first, middle or last hop; an updated intermediate hop means the stale
  value has its own next-hop fact and leads to a plausible wrong answer.
- Questions are built from separate noun-phrase and question templates
  (nested "the X of the Y of Z", possessives, relative clauses, questions
  ending in a preposition, direct questions), never from fact templates.

## Counts

- facts: %d
- single_hop: %d
- multi_hop: %d (2 hops: %d, 3 hops: %d)
- updated subject+relation pairs: %d (updated twice: %d)
- gap between a fact and its update: min %d, median %d, max %d lines
- chains where a stale intermediate value leads to a different answer: %d

## Schema

`facts` is a numbered list ("N. sentence"); when two facts share subject and
relation, the larger serial is current. Each question has `q`, `answers`
(gold first, then obvious aliases) and `outdated` (every final value
reachable through any outdated value at any hop, minus gold); multi-hop
items also have `hops`.

## Validation (run before writing and again on the re-read file)

- serials consecutive from 0; fact texts unique; fact count in 5,800-6,200
- per-pair history and newest value re-derived from serial order and
  compared with the generator's own history; one template per pair
- 150-170 updated pairs, 25-35 updated twice, none more than twice; gaps
  span from <= 10 to >= 2,000 lines
- single-hop: pair was updated; gold is the newest value; outdated = older
  values
- multi-hop: 80 two-hop and 40 three-hop chains; every hop's fact exists;
  chain resolves through newest values; at least one hop updated; no entity
  visited twice; outdated recomputed from all values at every hop; at least
  40 chains with a stale intermediate value leading elsewhere
- gold and aliases never in outdated; outdated never empty; gold not named
  in its question; no duplicate questions; no question equals or contains a
  fact sentence
""" % (SEED, ent_counts, len(rel_names), len(REL), stats["facts"], len(data["single_hop"]),
       len(data["multi_hop"]), n2, n3, stats["updated_pairs"], stats["twice"],
       stats["gap_min"], stats["gap_median"], stats["gap_max"], stats["stale_mid"])
    with open(README, "w", encoding="utf-8") as f:
        f.write(text)


def main():
    data, specs, text2rec, expected_newest = build()
    validate(data, specs, text2rec, expected_newest)
    blob = dump(data)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(blob)
    with open(OUT, encoding="utf-8") as f:
        raw = f.read()
    assert raw == blob
    reread = json.loads(raw)
    stats = validate(reread, specs, text2rec, expected_newest)
    write_readme(stats, reread)
    n2 = sum(1 for i in reread["multi_hop"] if i["hops"] == 2)
    n3 = sum(1 for i in reread["multi_hop"] if i["hops"] == 3)
    print("facts=%d single_hop=%d multi_hop=%d (2-hop %d, 3-hop %d) updated_pairs=%d "
          "twice=%d gaps=%d..%d stale_mid=%d relations=%d" % (
              stats["facts"], len(reread["single_hop"]), len(reread["multi_hop"]), n2, n3,
              stats["updated_pairs"], stats["twice"], stats["gap_min"], stats["gap_max"],
              stats["stale_mid"], len({r for (_, r) in REL})))
    print("validation passed (in memory and re-read file)")


if __name__ == "__main__":
    main()
