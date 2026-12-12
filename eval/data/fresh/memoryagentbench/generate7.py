#!/usr/bin/env python3
"""Generator for fresh set 7 (FactConsolidation style, blind, hand-written tables).

Run:  python3 -I generate7.py            (rebuilds set7.json and README7.md)
      python3 -I generate7.py --sample   (also prints a sample for proof-reading)

Standard library only, fixed seed, deterministic output.
"""
import collections
import hashlib
import json
import os
import random
import re
import sys

SEED = 20261213
N_FACTS = 6000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, "set7.json")
OUT_README = os.path.join(HERE, "README7.md")


def L(text):
    return [x.strip() for x in text.replace("\n", " ").split(";") if x.strip()]


# --------------------------------------------------------------------------
# Entity tables (hand-written; real, well-known names)
# --------------------------------------------------------------------------
E = collections.OrderedDict()

E["person"] = L("""
Albert Einstein; Isaac Newton; Marie Curie; Charles Darwin; Nikola Tesla; Galileo Galilei; Stephen Hawking;
Ada Lovelace; Alan Turing; Richard Feynman; Niels Bohr; Rosalind Franklin; Carl Sagan; Jane Goodall;
Thomas Edison; Michael Faraday; Louis Pasteur; Gregor Mendel; Johannes Kepler; Max Planck; Werner Heisenberg;
Erwin Schrodinger; Dmitri Mendeleev; Srinivasa Ramanujan; Alexander Fleming; Rachel Carson; Edwin Hubble;
Enrico Fermi; Grace Hopper; Tim Berners-Lee; Katherine Johnson; Neil deGrasse Tyson; Sigmund Freud; Carl Jung;
Noam Chomsky; Alexander Graham Bell; Guglielmo Marconi; James Watt; Blaise Pascal; Leonhard Euler;
Carl Friedrich Gauss; Archimedes; Pythagoras; Aristotle; Plato; Socrates; Confucius; Immanuel Kant;
Friedrich Nietzsche; Rene Descartes; Karl Marx; Adam Smith; John Maynard Keynes; Bertrand Russell;
Simone de Beauvoir; Hannah Arendt;
William Shakespeare; Jane Austen; Charles Dickens; Leo Tolstoy; Fyodor Dostoevsky; Mark Twain; Ernest Hemingway;
Virginia Woolf; George Orwell; Franz Kafka; Gabriel Garcia Marquez; Toni Morrison; Haruki Murakami; J. K. Rowling;
Stephen King; Agatha Christie; Oscar Wilde; Victor Hugo; Homer; Dante Alighieri; Miguel de Cervantes;
Johann Wolfgang von Goethe; Emily Dickinson; Edgar Allan Poe; James Joyce; Maya Angelou; Chinua Achebe;
Margaret Atwood; Salman Rushdie; Pablo Neruda; Jorge Luis Borges; Rabindranath Tagore; J. R. R. Tolkien;
Isaac Asimov; Arthur Conan Doyle; Mary Shelley; Herman Melville; F. Scott Fitzgerald; Sylvia Plath;
Kazuo Ishiguro; Umberto Eco; Paulo Coelho; Roald Dahl; Neil Gaiman; Ursula K. Le Guin; Octavia Butler;
Albert Camus; Jean-Paul Sartre; Anton Chekhov;
Leonardo da Vinci; Michelangelo; Pablo Picasso; Vincent van Gogh; Claude Monet; Salvador Dali; Frida Kahlo;
Rembrandt; Andy Warhol; Georgia O'Keeffe; Henri Matisse; Gustav Klimt; Edvard Munch; Johannes Vermeer; Banksy;
Auguste Rodin; Raphael; Paul Cezanne; Jackson Pollock; Yayoi Kusama; Frank Lloyd Wright; Zaha Hadid;
Antoni Gaudi; Coco Chanel;
Wolfgang Amadeus Mozart; Ludwig van Beethoven; Johann Sebastian Bach; Frederic Chopin; Pyotr Tchaikovsky;
Elvis Presley; Michael Jackson; Madonna; Beyonce; Taylor Swift; Bob Dylan; John Lennon; Paul McCartney;
David Bowie; Freddie Mercury; Aretha Franklin; Louis Armstrong; Miles Davis; Bob Marley; Jimi Hendrix; Prince;
Whitney Houston; Adele; Rihanna; Lady Gaga; Ed Sheeran; Bruce Springsteen; Stevie Wonder; Elton John;
Dolly Parton; Johnny Cash; Kanye West; Eminem; Shakira; Celine Dion; Billie Eilish; Kendrick Lamar;
Frank Sinatra; Ella Fitzgerald; Nina Simone; Luciano Pavarotti; Yo-Yo Ma; Ravi Shankar; Mick Jagger;
Kurt Cobain; Bono; Sting; Drake; Justin Bieber; Ariana Grande; Bad Bunny; Dua Lipa; Harry Styles;
Charlie Chaplin; Marilyn Monroe; Audrey Hepburn; Meryl Streep; Tom Hanks; Leonardo DiCaprio; Denzel Washington;
Morgan Freeman; Brad Pitt; Angelina Jolie; Julia Roberts; Robert De Niro; Al Pacino; Jack Nicholson; Tom Cruise;
Keanu Reeves; Scarlett Johansson; Natalie Portman; Cate Blanchett; Nicole Kidman; Emma Watson;
Jennifer Lawrence; Will Smith; Johnny Depp; Harrison Ford; Samuel L. Jackson; Viola Davis; Anthony Hopkins;
Judi Dench; Jackie Chan; Bruce Lee; Shah Rukh Khan; Amitabh Bachchan; Penelope Cruz; Sydney Sweeney;
Paris Hilton; Steven Spielberg; Martin Scorsese; Alfred Hitchcock; Stanley Kubrick; Quentin Tarantino;
Christopher Nolan; Akira Kurosawa; Hayao Miyazaki; Greta Gerwig; Ridley Scott; James Cameron; George Lucas;
Francis Ford Coppola; Wes Anderson; Bong Joon-ho; Pedro Almodovar; Sofia Coppola; Spike Lee; Clint Eastwood;
Orson Welles; Walt Disney; Oprah Winfrey; David Attenborough; Zendaya; Timothee Chalamet; Florence Pugh;
Margot Robbie; Ryan Gosling; Emma Stone; Pedro Pascal; Hugh Jackman; Kate Winslet; Daniel Day-Lewis;
Tilda Swinton;
Lionel Messi; Cristiano Ronaldo; Pele; Diego Maradona; Serena Williams; Venus Williams; Roger Federer;
Rafael Nadal; Novak Djokovic; Michael Jordan; LeBron James; Kobe Bryant; Usain Bolt; Muhammad Ali; Mike Tyson;
Tiger Woods; Michael Phelps; Simone Biles; Tom Brady; Babe Ruth; Wayne Gretzky; Sachin Tendulkar; Virat Kohli;
Lewis Hamilton; Michael Schumacher; Ayrton Senna; David Beckham; Zinedine Zidane; Neymar; Kylian Mbappe;
Naomi Osaka; Billie Jean King; Martina Navratilova; Steffi Graf; Jesse Owens; Carl Lewis; Nadia Comaneci;
Eliud Kipchoge; Mo Farah; Shaquille O'Neal; Stephen Curry; Magnus Carlsen; Garry Kasparov; Bobby Fischer;
Megan Rapinoe; Jackie Robinson; Max Verstappen; Erling Haaland; Mohamed Salah; Andres Iniesta; Johan Cruyff;
Yao Ming; Manny Pacquiao; Conor McGregor; Katie Ledecky; Tony Hawk; Lindsey Vonn; Shohei Ohtani;
George Washington; Abraham Lincoln; Thomas Jefferson; Benjamin Franklin; Franklin D. Roosevelt;
John F. Kennedy; Barack Obama; Winston Churchill; Margaret Thatcher; Queen Victoria; Elizabeth II;
Napoleon Bonaparte; Julius Caesar; Cleopatra; Alexander the Great; Genghis Khan; Mahatma Gandhi;
Nelson Mandela; Martin Luther King; Angela Merkel; Charles de Gaulle; Otto von Bismarck; Catherine the Great;
Peter the Great; Simon Bolivar; Che Guevara; Fidel Castro; Indira Gandhi; Jawaharlal Nehru; Mao Zedong;
Sun Yat-sen; Kofi Annan; Desmond Tutu; Mother Teresa; Joan of Arc; Florence Nightingale; Marco Polo;
Christopher Columbus; Ferdinand Magellan; Neil Armstrong; Yuri Gagarin; Amelia Earhart; Buzz Aldrin;
Sally Ride; Edmund Hillary; Tenzing Norgay; Roald Amundsen; Ernest Shackleton; Jacques Cousteau;
Malala Yousafzai; Greta Thunberg; Rosa Parks; Harriet Tubman; Frederick Douglass; Eleanor Roosevelt;
Golda Meir; Jacinda Ardern; Justin Trudeau; Emmanuel Macron; Theodore Roosevelt; Ronald Reagan;
Mikhail Gorbachev; Lech Walesa; Vaclav Havel; Mustafa Kemal Ataturk; Haile Selassie; Kwame Nkrumah;
Jomo Kenyatta; Lee Kuan Yew; Benazir Bhutto; Aung San Suu Kyi; Eva Peron; Hillary Clinton; Bill Clinton;
Jimmy Carter; Tony Blair; Shinzo Abe;
Steve Jobs; Bill Gates; Elon Musk; Jeff Bezos; Mark Zuckerberg; Warren Buffett; Henry Ford; Larry Page;
Sergey Brin; Jack Ma; Richard Branson; Tim Cook; Satya Nadella; Sundar Pichai; Sheryl Sandberg;
Howard Schultz; Phil Knight; Ingvar Kamprad; Akio Morita; Ratan Tata; Mukesh Ambani; Carlos Slim;
Bernard Arnault; Michael Bloomberg; Rupert Murdoch; Ted Turner; Andrew Carnegie; John D. Rockefeller;
J. P. Morgan; Estee Lauder; Enzo Ferrari; Soichiro Honda; Jensen Huang; Sam Altman; Reed Hastings;
Susan Wojcicki; Linus Torvalds; Steve Wozniak; Paul Allen; Larry Ellison; Michael Dell; Gordon Ramsay;
Jamie Oliver; Julia Child; Anthony Bourdain; Martha Stewart
""")

E["city"] = L("""
Tokyo; Delhi; Shanghai; Sao Paulo; Mexico City; Cairo; Mumbai; Beijing; Dhaka; Osaka; New York City; Karachi;
Buenos Aires; Istanbul; Kolkata; Manila; Lagos; Rio de Janeiro; Kinshasa; Los Angeles; Moscow; Lahore;
Bangalore; Paris; Bogota; Jakarta; Chennai; Lima; Bangkok; Seoul; Nagoya; Hyderabad; London; Tehran; Chicago;
Ho Chi Minh City; Hong Kong; Baghdad; Toronto; Santiago; Madrid; Houston; Dallas; Miami; Philadelphia;
Atlanta; Washington; Boston; Phoenix; Seattle; San Francisco; Detroit; Denver; Las Vegas; Nashville;
New Orleans; Portland; Austin; Lincoln; Victoria; Vancouver; Montreal; Ottawa; Havana; Caracas; Quito;
Montevideo; Lisbon; Porto; Barcelona; Seville; Valencia; Rome; Milan; Naples; Florence; Venice; Turin; Berlin;
Munich; Hamburg; Frankfurt; Cologne; Vienna; Salzburg; Zurich; Geneva; Amsterdam; Rotterdam; Brussels;
Antwerp; Copenhagen; Stockholm; Oslo; Helsinki; Reykjavik; Dublin; Edinburgh; Glasgow; Manchester; Liverpool;
Birmingham; Oxford; Cambridge; York; Warsaw; Krakow; Prague; Budapest; Bucharest; Sofia; Belgrade; Zagreb;
Athens; Kyiv; Saint Petersburg; Minsk; Riga; Vilnius; Tallinn; Ankara; Jerusalem; Tel Aviv; Beirut; Damascus;
Amman; Riyadh; Dubai; Abu Dhabi; Doha; Kuwait City; Muscat; Kabul; Islamabad; Kathmandu; Colombo; Yangon;
Hanoi; Phnom Penh; Kuala Lumpur; Singapore; Taipei; Kyoto; Yokohama; Sapporo; Busan; Pyongyang; Ulaanbaatar;
Tashkent; Almaty; Tbilisi; Yerevan; Baku; Sydney; Melbourne; Brisbane; Perth; Auckland; Wellington; Nairobi;
Addis Ababa; Dar es Salaam; Kampala; Accra; Dakar; Abuja; Casablanca; Marrakesh; Tunis; Algiers; Tripoli;
Khartoum; Johannesburg; Cape Town; Durban; Harare; Lusaka; Luanda; Maputo; Marseille; Lyon; Nice; Bordeaux
""")

E["country"] = L("""
France; Germany; Italy; Spain; Portugal; United Kingdom; Ireland; Netherlands; Belgium; Switzerland; Austria;
Denmark; Sweden; Norway; Finland; Iceland; Poland; Czech Republic; Hungary; Romania; Bulgaria; Greece; Serbia;
Croatia; Ukraine; Russia; Turkey; Georgia; Armenia; Israel; Jordan; Lebanon; Syria; Iraq; Iran; Saudi Arabia;
United Arab Emirates; Qatar; Oman; Yemen; Egypt; Libya; Tunisia; Algeria; Morocco; Sudan; Ethiopia; Kenya;
Tanzania; Uganda; Rwanda; Nigeria; Ghana; Senegal; Mali; Niger; Chad; Cameroon; Angola; Zambia; Zimbabwe;
Mozambique; Botswana; Namibia; South Africa; Madagascar; India; Pakistan; Bangladesh; Sri Lanka; Nepal;
Bhutan; Afghanistan; Kazakhstan; Uzbekistan; Mongolia; China; Japan; South Korea; North Korea; Vietnam;
Thailand; Cambodia; Laos; Myanmar; Malaysia; Indonesia; Philippines; Australia; New Zealand; Fiji;
Papua New Guinea; Canada; United States; Mexico; Cuba; Jamaica; Haiti; Dominican Republic; Guatemala;
Costa Rica; Panama; Colombia; Venezuela; Ecuador; Peru; Bolivia; Brazil; Paraguay; Uruguay; Argentina; Chile
""")

E["company"] = L("""
Apple; Microsoft; Amazon; Google; Meta; Tesla; Nvidia; Intel; IBM; Oracle; Samsung; Sony; Toyota; Honda;
Nissan; Volkswagen; BMW; Mercedes-Benz; Ford; General Motors; General Electric; General Dynamics; Boeing;
Airbus; Lockheed Martin; Siemens; Bosch; Philips; Nokia; Ericsson; Huawei; Xiaomi; Alibaba; Tencent; Baidu;
Netflix; Disney; Paramount; Universal Pictures; Columbia Pictures; Pixar; Spotify; Uber; Airbnb; PayPal; Visa;
Mastercard; American Express; JPMorgan Chase; Goldman Sachs; Morgan Stanley; HSBC; Barclays; Deutsche Bank;
UBS; Credit Suisse; Citigroup; Bank of America; Wells Fargo; BlackRock; Berkshire Hathaway; Walmart; Costco;
Target; IKEA; Zara; H&M; Nike; Adidas; Puma; Gucci; Louis Vuitton; Chanel; Hermes; Rolex; Coca-Cola; PepsiCo;
Nestle; Unilever; Procter & Gamble; Johnson & Johnson; Pfizer; Moderna; Novartis; Roche; Bayer; AstraZeneca;
McDonald's; Starbucks; Burger King; KFC; Subway; Domino's; Shell; ExxonMobil; Chevron; TotalEnergies;
Saudi Aramco; Gazprom; Tata Group; Reliance Industries; Infosys; Hyundai; Kia; Panasonic; Canon; Nikon;
Nintendo; Sega; Capcom; Ubisoft; Electronic Arts; Activision; Blizzard Entertainment; Rockstar Games; Valve;
Epic Games; Adobe; Salesforce; Cisco; Dell; Lenovo; Qualcomm; AMD; TSMC; SpaceX; OpenAI; Twitter; LinkedIn;
Reddit; eBay; Penguin Random House; HarperCollins; Simon & Schuster; Macmillan; Hachette; Ferrari; Porsche;
Volvo; Renault; Peugeot; Fiat; Lego; Mattel; Hasbro; FedEx; DHL; Maersk
""")

E["university"] = L("""
Harvard University; Yale University; Princeton University; Stanford University; Columbia University;
Cornell University; Brown University; Dartmouth College; Duke University; Johns Hopkins University;
Northwestern University; New York University; Georgetown University; University of Chicago;
University of Pennsylvania; University of Michigan; University of Toronto; McGill University;
University of Oxford; University of Cambridge; Imperial College London; University of Edinburgh;
King's College London; London School of Economics; Trinity College Dublin; Sorbonne University;
Heidelberg University; Humboldt University of Berlin; ETH Zurich; Leiden University; Uppsala University;
University of Copenhagen; University of Bologna; University of Salamanca; Charles University;
Jagiellonian University; Moscow State University; University of Tokyo; Kyoto University; Peking University;
Tsinghua University; Seoul National University; National University of Singapore; University of Hong Kong;
University of Delhi; University of Melbourne; University of Sydney; Australian National University;
University of Cape Town; Cairo University; University of Nairobi; University of Sao Paulo;
University of Buenos Aires; Massachusetts Institute of Technology; California Institute of Technology;
Carnegie Mellon University; Rice University; Vanderbilt University; University of Texas at Austin;
Boston University; Boston College; Oxford Brookes University; Georgia Institute of Technology;
University of Georgia; Lincoln University; Victoria University of Wellington; Queen's University
""")

E["book"] = L("""
Pride and Prejudice; War and Peace; Crime and Punishment; Moby-Dick; Ulysses; Don Quixote; The Great Gatsby;
To Kill a Mockingbird; Nineteen Eighty-Four; Animal Farm; Brave New World; The Catcher in the Rye;
Lord of the Flies; The Hobbit; The Lord of the Rings; Jane Eyre; Wuthering Heights; Great Expectations;
Oliver Twist; A Tale of Two Cities; Les Miserables; The Count of Monte Cristo; Anna Karenina;
The Brothers Karamazov; Madame Bovary; The Odyssey; The Iliad; The Divine Comedy; Hamlet; Macbeth;
Frankenstein; Dracula; The Picture of Dorian Gray; Alice's Adventures in Wonderland; Treasure Island;
Robinson Crusoe; Gulliver's Travels; The Adventures of Huckleberry Finn; Little Women;
The Old Man and the Sea; The Grapes of Wrath; Of Mice and Men; One Hundred Years of Solitude;
Love in the Time of Cholera; The Trial; The Metamorphosis; The Stranger; The Little Prince;
The Name of the Rose; The Alchemist; Things Fall Apart; Beloved; The Handmaid's Tale; Midnight's Children;
Norwegian Wood; Kafka on the Shore; The Kite Runner; Life of Pi; The Da Vinci Code; Gone Girl;
The Hunger Games; Twilight; Dune; Foundation; Neuromancer; Fahrenheit 451; Slaughterhouse-Five; Catch-22;
The Shining; The Godfather; Jaws; Jurassic Park; Psycho; The Martian; Ender's Game;
The Hitchhiker's Guide to the Galaxy; A Brief History of Time; Sapiens; On the Origin of Species;
The Wealth of Nations; The Prince; The Art of War; The Republic; Walden; Silent Spring; Cosmos;
The Second Sex; Lolita; Rebecca; Emma; Middlemarch; Heart of Darkness; The Sun Also Rises;
Gone with the Wind; The Road; Blood Meridian; Atonement; The Remains of the Day; Never Let Me Go
""")

E["film"] = L("""
Citizen Kane; Casablanca; Gone with the Wind; The Godfather; Jaws; Star Wars; Jurassic Park; Titanic; Avatar;
The Matrix; Inception; Interstellar; The Dark Knight; Pulp Fiction; Fight Club; Forrest Gump;
The Shawshank Redemption; Schindler's List; Goodfellas; Taxi Driver; Raging Bull; Psycho; Vertigo;
Rear Window; The Shining; 2001: A Space Odyssey; A Clockwork Orange; Blade Runner; Alien; Gladiator;
Braveheart; The Lion King; Toy Story; Finding Nemo; Frozen; Spirited Away; My Neighbor Totoro; Seven Samurai;
Rashomon; Parasite; Oldboy; Amelie; La Dolce Vita; Cinema Paradiso; Life Is Beautiful; The Sound of Music;
Singin' in the Rain; The Wizard of Oz; Lawrence of Arabia; Ben-Hur; Rocky; Top Gun; Back to the Future;
Raiders of the Lost Ark; The Terminator; Die Hard; Home Alone; Pretty Woman; The Silence of the Lambs;
The Usual Suspects; Fargo; The Big Lebowski; No Country for Old Men; There Will Be Blood; La La Land;
Moonlight; Get Out; Black Panther; Wonder Woman; Barbie; Oppenheimer; Dune; Frankenstein; Dracula; Chicago;
Munich; Philadelphia; Lincoln; Gandhi; Amadeus; Hamlet; Macbeth; Emma; Rebecca; Little Women;
The Great Gatsby; Life of Pi; The Martian; Gone Girl; The Hunger Games; Twilight; Mad Max: Fury Road;
The Grand Budapest Hotel; Lost in Translation; Slumdog Millionaire; Crouching Tiger, Hidden Dragon;
City of God; Pan's Labyrinth; The Truman Show; Groundhog Day; Ghostbusters; Jumanji; Shrek; WALL-E;
Ratatouille; Coco; Casino Royale; Skyfall; Notting Hill; Roman Holiday
""")

E["sport"] = L("""
football; American football; basketball; baseball; cricket; tennis; golf; rugby; ice hockey; field hockey;
volleyball; handball; badminton; table tennis; squash; boxing; wrestling; judo; karate; taekwondo; fencing;
archery; swimming; diving; water polo; rowing; sailing; surfing; skiing; snowboarding; figure skating;
curling; cycling; gymnastics; weightlifting; polo; lacrosse; darts; snooker; chess; bowling; skateboarding;
sumo; kabaddi; netball; softball; triathlon
""")

E["language"] = L("""
English; French; German; Spanish; Portuguese; Italian; Dutch; Swedish; Norwegian; Danish; Finnish; Icelandic;
Polish; Czech; Hungarian; Romanian; Bulgarian; Greek; Russian; Ukrainian; Turkish; Arabic; Hebrew; Persian;
Urdu; Hindi; Bengali; Tamil; Telugu; Punjabi; Nepali; Sinhala; Mandarin; Cantonese; Japanese; Korean;
Vietnamese; Thai; Khmer; Burmese; Malay; Indonesian; Tagalog; Swahili; Amharic; Yoruba; Zulu; Hausa; Somali;
Latin; Sanskrit; Welsh; Irish; Basque; Catalan; Maori; Quechua; Hawaiian; Esperanto; Mongolian; Georgian;
Armenian
""")

E["club"] = L("""
Real Madrid; FC Barcelona; Atletico Madrid; Sevilla FC; Manchester United; Manchester City; Liverpool FC;
Chelsea; Arsenal; Tottenham Hotspur; Everton; Newcastle United; Aston Villa; West Ham United; Leeds United;
Celtic; Rangers; Bayern Munich; Borussia Dortmund; RB Leipzig; Bayer Leverkusen; Juventus; AC Milan;
Inter Milan; AS Roma; Napoli; Lazio; Fiorentina; Paris Saint-Germain; Olympique de Marseille;
Olympique Lyonnais; AS Monaco; Ajax; PSV Eindhoven; Feyenoord; Benfica; FC Porto; Sporting CP; Galatasaray;
Fenerbahce; Besiktas; Boca Juniors; River Plate; Flamengo; Santos FC; Corinthians; Palmeiras; Club America;
LA Galaxy; Inter Miami; Al Ahly; Al Hilal; Kaizer Chiefs; Shakhtar Donetsk; Dynamo Kyiv; Red Star Belgrade;
Olympiacos; Anderlecht; Club Brugge
""")

E["band"] = L("""
The Beatles; The Rolling Stones; Led Zeppelin; Pink Floyd; Queen; The Who; The Doors; Nirvana; Radiohead;
Coldplay; Oasis; Blur; The Clash; Sex Pistols; Ramones; Metallica; Iron Maiden; Black Sabbath; AC/DC;
Guns N' Roses; Aerosmith; Bon Jovi; Kiss; Eagles; Fleetwood Mac; ABBA; Bee Gees; The Beach Boys; Chicago;
Boston; Kansas; Genesis; Journey; Foreigner; Toto; Red Hot Chili Peppers; Pearl Jam; Foo Fighters; Green Day;
Linkin Park; The Killers; Arctic Monkeys; Daft Punk; Kraftwerk; Depeche Mode; The Cure; Joy Division;
Talking Heads; Blondie; The Police; Dire Straits; The Velvet Underground; BTS; Blackpink; One Direction;
Spice Girls; Destiny's Child; Maroon 5; Imagine Dragons; Tame Impala
""")

E["museum"] = L("""
Louvre; British Museum; Metropolitan Museum of Art; Museum of Modern Art; Prado Museum; Uffizi Gallery;
Vatican Museums; Hermitage Museum; Rijksmuseum; Van Gogh Museum; Tate Modern; National Gallery;
Musee d'Orsay; Centre Pompidou; Guggenheim Museum; Smithsonian Institution; Art Institute of Chicago;
Getty Center; Victoria and Albert Museum; Natural History Museum; Acropolis Museum; Pergamon Museum;
Egyptian Museum; National Palace Museum; Tokyo National Museum; Reina Sofia Museum; Rodin Museum;
Picasso Museum; Munch Museum; Kunsthistorisches Museum; Belvedere Palace; Tretyakov Gallery; Pushkin Museum;
National Museum of Anthropology; Zeitz Museum; Museum of Islamic Art
""")

E["painting"] = L("""
Mona Lisa; The Last Supper; The Starry Night; Sunflowers; Guernica; The Scream; The Kiss;
Girl with a Pearl Earring; The Night Watch; The Birth of Venus; Las Meninas; The Persistence of Memory;
The Garden of Earthly Delights; American Gothic; Water Lilies; Impression, Sunrise; The Creation of Adam;
The School of Athens; Liberty Leading the People; The Great Wave off Kanagawa; Nighthawks; The Son of Man;
The Hay Wain; Whistler's Mother; The Arnolfini Portrait; The Raft of the Medusa; Olympia;
A Sunday Afternoon on the Island of La Grande Jatte; The Third of May 1808; The Sleeping Gypsy; The Dance;
Campbell's Soup Cans; The Two Fridas; Christina's World; The Card Players; The Ambassadors; The Swing;
Primavera; The Milkmaid; Lady with an Ermine; The Fighting Temeraire; The Potato Eaters;
Cafe Terrace at Night
""")

E["airline"] = L("""
Delta Air Lines; American Airlines; United Airlines; Southwest Airlines; Air Canada; British Airways;
Virgin Atlantic; Air France; Lufthansa; KLM; Iberia; Alitalia; Swiss International Air Lines;
Austrian Airlines; Scandinavian Airlines; Finnair; Aeroflot; Turkish Airlines; Emirates; Etihad Airways;
Qatar Airways; Saudia; EgyptAir; Ethiopian Airlines; Kenya Airways; South African Airways; Air India;
Singapore Airlines; Cathay Pacific; Japan Airlines; All Nippon Airways; Korean Air; Thai Airways; Qantas;
Air New Zealand; LATAM Airlines; Avianca; Aeromexico; Ryanair; JetBlue
""")

E["newspaper"] = L("""
The New York Times; The Washington Post; The Wall Street Journal; USA Today; Los Angeles Times;
Chicago Tribune; The Boston Globe; The Guardian; The Times; The Daily Telegraph; Financial Times;
The Independent; Le Monde; Le Figaro; Liberation; Die Zeit; Frankfurter Allgemeine Zeitung;
Suddeutsche Zeitung; El Pais; El Mundo; La Vanguardia; Corriere della Sera; La Repubblica; La Stampa;
The Irish Times; The Globe and Mail; Toronto Star; The Sydney Morning Herald; The Times of India; The Hindu;
Hindustan Times; The Japan Times; Asahi Shimbun; Yomiuri Shimbun; South China Morning Post;
The Straits Times; Haaretz; Al-Ahram; Clarin; O Globo; Pravda; Izvestia; The Moscow Times
""")

E["game"] = L("""
Tetris; Super Mario 64; Pac-Man; The Legend of Zelda; Minecraft; Fortnite; Grand Theft Auto V; The Witcher 3;
Skyrim; Dark Souls; Elden Ring; Half-Life; Portal; Doom; Quake; StarCraft; World of Warcraft; Diablo;
Overwatch; League of Legends; Dota 2; Counter-Strike; Halo; Gears of War; God of War; The Last of Us;
Uncharted; Red Dead Redemption; Final Fantasy VII; Metal Gear Solid; Resident Evil; Street Fighter II;
Mortal Kombat; Sonic the Hedgehog; Pokemon Red; Animal Crossing; The Sims; SimCity; Civilization;
Age of Empires; Assassin's Creed; Call of Duty; Rocket League; Among Us; Cyberpunk 2077; Baldur's Gate 3;
Hades; Celeste; Stardew Valley; Hollow Knight; Space Invaders; Donkey Kong; Pong
""")

E["river"] = L("""
Nile; Amazon; Yangtze; Mississippi; Danube; Rhine; Seine; Thames; Volga; Ganges; Indus; Mekong; Yellow River;
Congo; Niger; Zambezi; Euphrates; Tigris; Jordan; Colorado; Rio Grande; Hudson; Missouri; Columbia;
Saint Lawrence; Orinoco; Parana; Tagus; Ebro; Loire; Rhone; Elbe; Oder; Vistula; Dnieper; Tiber; Murray;
Brahmaputra; Irrawaddy
""")

E["mountain"] = L("""
Mount Everest; K2; Kangchenjunga; Mont Blanc; Matterhorn; Eiger; Mount Kilimanjaro; Mount Kenya; Mount Fuji;
Denali; Mount Rainier; Mount Whitney; Aconcagua; Mount Elbrus; Mount Ararat; Mount Olympus; Mount Etna;
Mount Vesuvius; Ben Nevis; Table Mountain; Mount Cook; Mount Kosciuszko; Annapurna; Nanga Parbat; Lhotse;
Makalu; Mount Logan; Pico de Orizaba; Chimborazo; Cotopaxi; Mount Sinai; Zugspitze; Mount Triglav;
Mount Athos; Mauna Kea; Mount Erebus
""")

E["instrument"] = L("""
piano; violin; cello; guitar; flute; clarinet; oboe; trumpet; trombone; saxophone; harp; snare drum; accordion;
banjo; mandolin; ukulele; sitar; tabla; harmonica; ocarina; organ; harpsichord; viola; double bass; bassoon;
tuba; French horn; xylophone; didgeridoo; lute; zither; theremin; synthesizer; bouzouki; erhu; koto
""")

E["dish"] = L("""
sushi; ramen; pizza; lasagna; paella; tacos; burritos; biryani; pad thai; pho; dim sum; Peking duck; kimchi;
bibimbap; falafel; hummus; shawarma; kebab; moussaka; goulash; pierogi; borscht; schnitzel; bratwurst; fondue;
raclette; croissants; ratatouille; bouillabaisse; fish and chips; haggis; Irish stew; poutine; hamburgers;
hot dogs; gumbo; jambalaya; ceviche; empanadas; feijoada; jerk chicken; couscous; tagine; jollof rice;
injera; bobotie; satay; nasi goreng; rendang; laksa; adobo; tempura; risotto; gnocchi; tiramisu; gazpacho;
pavlova; baklava; dumplings
""")

E["award"] = L("""
Nobel Peace Prize; Nobel Prize in Physics; Nobel Prize in Literature; Pulitzer Prize; Booker Prize;
Fields Medal; Turing Award; Palme d'Or; Golden Lion; Golden Bear; Ballon d'Or; Pritzker Prize; Abel Prize;
Templeton Prize; Wolf Prize; Lasker Award; Hugo Award; Nebula Award; Kyoto Prize; Right Livelihood Award;
Sakharov Prize; Polar Music Prize; Praemium Imperiale; Goncourt Prize; Cervantes Prize; Kluge Prize;
Breakthrough Prize; Crafoord Prize; Shaw Prize; Tang Prize
""")

E["currency"] = L("""
dollar; euro; pound; yen; yuan; rupee; ruble; peso; franc; krona; krone; zloty; forint; lira; shekel; dinar;
dirham; riyal; rand; naira; shilling; baht; ringgit; rupiah; dong; tenge; lev; koruna; leu; hryvnia; birr;
cedi; kwacha
""")

E["animal"] = L("""
lion; tiger; elephant; eagle; bear; wolf; kangaroo; kiwi; panda; giraffe; zebra; leopard; jaguar; condor;
falcon; owl; swan; stork; crane; dolphin; whale; shark; turtle; crocodile; cobra; horse; bull; bison; moose;
reindeer; lynx; fox; beaver; otter; koala; emu; llama; alpaca; camel; oryx; springbok; rhinoceros;
hippopotamus; gorilla; chimpanzee; lemur; penguin; albatross; flamingo; peacock; rooster
""")

E["occupation"] = L("""
architect; physicist; chemist; biologist; surgeon; dentist; nurse; lawyer; judge; journalist; novelist; poet;
painter; sculptor; photographer; composer; conductor; chef; baker; farmer; fisherman; carpenter; electrician;
plumber; pilot; astronaut; sailor; soldier; diplomat; economist; accountant; banker; engineer; programmer;
teacher; librarian; translator; historian; archaeologist; geologist; astronomer; mathematician; veterinarian;
pharmacist; firefighter; detective; tailor; florist; beekeeper
""")

E["industry"] = L("""
aerospace; automotive; banking; insurance; pharmaceutical; biotechnology; telecommunications; semiconductor;
software; retail; fashion; hospitality; shipping; mining; steel; oil and gas; renewable energy; agriculture;
food processing; publishing; film; music; video game; advertising; construction; real estate; logistics;
tourism; cosmetics; toy; furniture; textile; defence; railway; aviation
""")

E["continent"] = L("Africa; Asia; Europe; North America; South America; Oceania; Antarctica")

# --------------------------------------------------------------------------
# Articles, type nouns, aliases
# --------------------------------------------------------------------------
THE_NAMES = {
    "country": {"United States", "United Kingdom", "Netherlands", "Philippines", "Czech Republic",
                "United Arab Emirates", "Dominican Republic"},
    "university": {"London School of Economics", "Massachusetts Institute of Technology",
                   "California Institute of Technology", "Australian National University",
                   "National University of Singapore", "Georgia Institute of Technology",
                   "Humboldt University of Berlin", "Victoria University of Wellington"},
    "newspaper": {"Financial Times", "Los Angeles Times", "Chicago Tribune", "Toronto Star", "Hindustan Times",
                  "Asahi Shimbun", "Yomiuri Shimbun", "South China Morning Post",
                  "Frankfurter Allgemeine Zeitung", "Suddeutsche Zeitung"},
    "mountain": {"Matterhorn", "Eiger", "Zugspitze"},
}
THE_TYPES = {"river", "instrument", "award", "museum"}
NO_THE = {("museum", "Tate Modern")}
QNOUN = {"film": "the film", "book": "the book", "band": "the band", "game": "the video game",
         "painting": "the painting"}
NOUN = {"person": "person", "city": "city", "country": "country", "company": "company",
        "university": "university", "book": "book", "film": "film", "sport": "sport", "language": "language",
        "club": "club", "band": "band", "museum": "museum", "painting": "painting", "airline": "airline",
        "newspaper": "newspaper", "game": "game", "river": "river", "mountain": "mountain",
        "instrument": "instrument", "dish": "dish", "award": "award"}

ALIAS = {
    ("country", "United States"): ["USA", "United States of America"],
    ("country", "United Kingdom"): ["UK"],
    ("city", "New York City"): ["New York", "NYC"],
    ("city", "Washington"): ["Washington, D.C."],
    ("university", "Massachusetts Institute of Technology"): ["MIT"],
    ("university", "California Institute of Technology"): ["Caltech"],
    ("university", "London School of Economics"): ["LSE"],
    ("university", "University of Oxford"): ["Oxford University"],
    ("university", "University of Cambridge"): ["Cambridge University"],
    ("university", "Harvard University"): ["Harvard"],
    ("university", "Yale University"): ["Yale"],
    ("university", "Stanford University"): ["Stanford"],
    ("university", "Princeton University"): ["Princeton"],
    ("club", "Paris Saint-Germain"): ["PSG"],
    ("museum", "Museum of Modern Art"): ["MoMA"],
    ("museum", "Metropolitan Museum of Art"): ["the Met"],
    ("mountain", "Mount Everest"): ["Everest"],
    ("mountain", "Mount Kilimanjaro"): ["Kilimanjaro"],
    ("mountain", "Mount Fuji"): ["Fuji"],
    ("language", "Mandarin"): ["Mandarin Chinese"],
    ("sport", "football"): ["soccer"],
    ("sport", "table tennis"): ["ping pong"],
    ("book", "Nineteen Eighty-Four"): ["1984"],
    ("person", "Elizabeth II"): ["Queen Elizabeth II"],
    ("company", "General Motors"): ["GM"],
    ("company", "Procter & Gamble"): ["P&G"],
    ("company", "Volkswagen"): ["VW"],
}


def m(t, name):
    """Mention of an entity inside a sentence (adds 'the' where English needs it)."""
    if (t, name) in NO_THE:
        return name
    if t in THE_TYPES or name in THE_NAMES.get(t, ()):
        return "the " + name
    if t == "university" and name.startswith("University of"):
        return "the " + name
    return name


def qm(t, name):
    """Mention of the starting entity inside a question."""
    if t in QNOUN:
        return QNOUN[t] + " " + name
    return m(t, name)


def an(name):
    return ("an " if name[0].lower() in "aeiou" else "a ") + name


def cap(s):
    return s[0].upper() + s[1:]


def answers_for(t, name):
    out = [name]
    mm = m(t, name)
    if mm != name:
        out.append(mm)
    if t == "river" and not name.endswith("River") and name != "Rio Grande":
        out.append(name + " River")
    for a in ALIAS.get((t, name), []):
        if a not in out:
            out.append(a)
    return out


# --------------------------------------------------------------------------
# Relations: id, subject type, object type, fact template,
#            nestable question templates, single-hop-only question templates, noun phrases
# --------------------------------------------------------------------------
Rel = collections.namedtuple("Rel", "id s o f q q1 np")
RELS = [Rel(*r) for r in [
    # ---- person
    ("p_born", "person", "city", "{s} was born in {o}.",
     ["Where was {x} born?", "In which city was {x} born?", "What is the birthplace of {x}?"],
     ["What is {x}'s city of birth?"],
     ["the city where {x} was born", "the birthplace of {x}"]),
    ("p_lives", "person", "city", "{s} currently lives in {o}.",
     ["Where does {x} live now?", "Which city does {x} currently live in?",
      "In which city does {x} live these days?"],
     ["Which city is {x}'s current home?"],
     ["the city where {x} currently lives", "the city {x} lives in now"]),
    ("p_citizen", "person", "country", "{s} is a citizen of {o}.",
     ["Which country is {x} a citizen of?", "Of which country is {x} a citizen?",
      "What country does {x} hold citizenship in?"],
     ["What is {x}'s country of citizenship?"],
     ["the country {x} is a citizen of", "the country of which {x} is a citizen"]),
    ("p_employer", "person", "company", "The employer of {s} is {o}.",
     ["Which company does {x} work for?", "Who employs {x}?", "What company is {x} employed by?"],
     ["Who is {x}'s employer?"],
     ["the company {x} works for", "the company that employs {x}"]),
    ("p_alma", "person", "university", "{s} graduated from {o}.",
     ["Which university did {x} graduate from?", "From which university did {x} graduate?",
      "Where did {x} get a university degree?"],
     ["What is {x}'s alma mater?"],
     ["the university {x} graduated from", "the university from which {x} graduated"]),
    ("p_sport", "person", "sport", "The sport that {s} plays is {o}.",
     ["Which sport does {x} play?", "What sport is played by {x}?"],
     ["What is {x}'s sport?"],
     ["the sport {x} plays", "the sport played by {x}"]),
    ("p_lang", "person", "language", "{s}'s mother tongue is {o}.",
     ["What is the mother tongue of {x}?", "Which language is the mother tongue of {x}?",
      "What language did {x} grow up speaking?"],
     ["What is {x}'s mother tongue?", "What is {x}'s first language?"],
     ["the mother tongue of {x}", "the language that is the mother tongue of {x}"]),
    ("p_spouse", "person", "person", "{s} is married to {o}.",
     ["Who is {x} married to?", "Who is the spouse of {x}?", "To whom is {x} married?"],
     ["Who is {x}'s spouse?"],
     ["the person {x} is married to", "the spouse of {x}"]),
    ("p_instr", "person", "instrument", "{o} is the instrument that {s} plays.",
     ["Which instrument does {x} play?", "What instrument is played by {x}?",
      "What musical instrument does {x} play?"],
     ["What is {x}'s instrument?"],
     ["the instrument {x} plays", "the instrument played by {x}"]),
    ("p_occ", "person", "occupation", "{s} works as {oa}.",
     ["What does {x} do for a living?", "What is the occupation of {x}?", "What is the profession of {x}?"],
     ["What is {x}'s job?"],
     []),
    ("p_club", "person", "club", "{s} is a supporter of {o}.",
     ["Which football club does {x} support?", "What football club is {x} a fan of?"],
     ["Which football club is {x}'s team?"],
     ["the football club {x} supports", "the football club supported by {x}"]),
    ("p_mentor", "person", "person", "{s} was mentored by {o}.",
     ["Who mentored {x}?", "Who was the mentor of {x}?", "By whom was {x} mentored?"],
     ["Who was {x}'s mentor?"],
     ["the person who mentored {x}", "the mentor of {x}"]),
    ("p_book", "person", "book", "The book that {s} recommends most often is {o}.",
     ["Which book does {x} recommend most often?", "What book is recommended most often by {x}?"],
     ["What is {x}'s most recommended book?"],
     ["the book {x} recommends most often", "the book that {x} most often recommends"]),
    ("p_film", "person", "film", "{s} made a screen debut in the film {o}.",
     ["In which film did {x} make a screen debut?", "Which film marked the screen debut of {x}?"],
     ["What was {x}'s debut film?"],
     ["the film in which {x} made a screen debut", "the film that marked the screen debut of {x}"]),
    ("p_dish", "person", "dish", "{s}'s favourite dish is {o}.",
     ["What is the favourite dish of {x}?", "Which dish does {x} like best?"],
     ["What is {x}'s favourite dish?", "What is {x}'s favourite thing to eat?"],
     ["the favourite dish of {x}", "the dish {x} likes best"]),
    ("p_award", "person", "award", "{s} was awarded {o}.",
     ["Which award did {x} receive?", "What award was given to {x}?", "Which prize or award went to {x}?"],
     [],
     ["the award {x} received", "the award given to {x}"]),
    ("p_paper", "person", "newspaper", "{s} writes a column for {o}.",
     ["Which newspaper does {x} write a column for?", "For which newspaper does {x} write a column?"],
     ["Which newspaper carries {x}'s column?"],
     ["the newspaper {x} writes a column for", "the newspaper for which {x} writes a column"]),
    ("p_game", "person", "game", "The video game that {s} plays most is {o}.",
     ["Which video game does {x} play most?", "What video game is played most by {x}?"],
     ["What is {x}'s most-played video game?"],
     ["the video game {x} plays most", "the video game played most by {x}"]),
    ("p_museum", "person", "museum", "{s} sits on the board of {o}.",
     ["On the board of which museum does {x} sit?", "Which museum has {x} on its board?"],
     [],
     ["the museum whose board {x} sits on", "the museum that has {x} on its board"]),
    ("p_band", "person", "band", "The band that {s} listens to most is {o}.",
     ["Which band does {x} listen to most?", "What band is listened to most by {x}?"],
     ["What is {x}'s most listened-to band?"],
     ["the band {x} listens to most", "the band that {x} listens to most"]),
    # ---- city
    ("c_country", "city", "country", "{s} is a city in {o}.",
     ["In which country is {x} located?", "What country does {x} belong to?", "{x} is in which country?"],
     ["Which country is {x} in?"],
     ["the country where {x} is located", "the country that {x} belongs to"]),
    ("c_mayor", "city", "person", "The mayor of {s} is {o}.",
     ["Who is the mayor of {x}?", "Who serves as mayor of {x}?", "Who holds the office of mayor in {x}?"],
     ["Who is {x}'s mayor?"],
     ["the mayor of {x}", "the person who serves as mayor of {x}"]),
    ("c_twin", "city", "city", "{s} is twinned with {o}.",
     ["What is the twin city of {x}?", "Which city counts as the twin city of {x}?"],
     ["What is {x}'s twin city?", "Which city is {x} twinned with?"],
     ["the twin city of {x}", "the city that {x} is twinned with"]),
    ("c_employer", "city", "company", "The largest employer in {s} is {o}.",
     ["Which company is the largest employer in {x}?", "What is the largest employer in {x}?",
      "Which company employs the most people in {x}?"],
     [],
     ["the largest employer in {x}", "the company that is the largest employer in {x}"]),
    ("c_river", "city", "river", "The river that flows through {s} is {o}.",
     ["Which river flows through {x}?", "What river runs through {x}?"],
     [],
     ["the river that flows through {x}", "the river flowing through {x}"]),
    ("c_univ", "city", "university", "The oldest university in {s} is {o}.",
     ["Which university is the oldest in {x}?", "What is the oldest university in {x}?"],
     ["What is {x}'s oldest university?"],
     ["the oldest university in {x}"]),
    ("c_paper", "city", "newspaper", "The biggest-selling newspaper in {s} is {o}.",
     ["Which newspaper sells the most copies in {x}?", "What is the biggest-selling newspaper in {x}?"],
     ["What is {x}'s biggest-selling newspaper?"],
     ["the biggest-selling newspaper in {x}", "the newspaper that sells the most copies in {x}"]),
    ("c_airline", "city", "airline", "The main airline serving {s} is {o}.",
     ["Which airline is the main one serving {x}?", "What is the main airline serving {x}?"],
     [],
     ["the main airline serving {x}", "the airline that mainly serves {x}"]),
    ("c_dish", "city", "dish", "The signature dish of {s} is {o}.",
     ["What is the signature dish of {x}?", "Which dish is the signature dish of {x}?"],
     ["What is {x}'s signature dish?"],
     ["the signature dish of {x}"]),
    # ---- country
    ("n_capital", "country", "city", "The capital of {s} is {o}.",
     ["What is the capital of {x}?", "Which city is the capital of {x}?",
      "Which city serves as the capital of {x}?"],
     [],
     ["the capital of {x}", "the capital city of {x}"]),
    ("n_lang", "country", "language", "The official language of {s} is {o}.",
     ["What is the official language of {x}?", "Which language is official in {x}?"],
     [],
     ["the official language of {x}", "the language that is official in {x}"]),
    ("n_head", "country", "person", "{o} is the head of state of {s}.",
     ["Who is the head of state of {x}?", "Which person is the head of state of {x}?"],
     [],
     ["the head of state of {x}", "the person who is head of state of {x}"]),
    ("n_currency", "country", "currency", "{s} uses the {o} as its currency.",
     ["What currency is used in {x}?", "Which currency does {x} use?", "What is the currency of {x}?"],
     [],
     []),
    ("n_continent", "country", "continent", "{s} lies on the continent of {o}.",
     ["On which continent does {x} lie?", "Which continent is {x} part of?"],
     [],
     []),
    ("n_sport", "country", "sport", "The national sport of {s} is {o}.",
     ["What is the national sport of {x}?", "Which sport is the national sport of {x}?"],
     [],
     ["the national sport of {x}"]),
    ("n_animal", "country", "animal", "The national animal of {s} is the {o}.",
     ["What is the national animal of {x}?", "Which animal is the national animal of {x}?"],
     [],
     []),
    ("n_mountain", "country", "mountain", "The highest mountain in {s} is {o}.",
     ["What is the highest mountain in {x}?", "Which mountain is the highest in {x}?"],
     [],
     ["the highest mountain in {x}", "the mountain that is the highest in {x}"]),
    ("n_dish", "country", "dish", "The national dish of {s} is {o}.",
     ["What is the national dish of {x}?", "Which dish is the national dish of {x}?"],
     [],
     ["the national dish of {x}"]),
    ("n_airline", "country", "airline", "The flag carrier of {s} is {o}.",
     ["Which airline is the flag carrier of {x}?", "What is the flag carrier of {x}?"],
     [],
     ["the flag carrier of {x}", "the airline that is the flag carrier of {x}"]),
    ("n_river", "country", "river", "The longest river in {s} is {o}.",
     ["What is the longest river in {x}?", "Which river is the longest in {x}?"],
     [],
     ["the longest river in {x}"]),
    # ---- company
    ("co_hq", "company", "city", "{s} is headquartered in {o}.",
     ["Where is {x} headquartered?", "In which city is the headquarters of {x}?",
      "Which city hosts the headquarters of {x}?"],
     ["Where are {x}'s headquarters?"],
     ["the city where {x} is headquartered", "the city that hosts the headquarters of {x}"]),
    ("co_ceo", "company", "person", "The chief executive of {s} is {o}.",
     ["Who is the chief executive of {x}?", "Who is the CEO of {x}?", "Who holds the top job at {x}?"],
     ["Who is {x}'s CEO?", "Who runs {x} as chief executive?"],
     ["the chief executive of {x}", "the CEO of {x}"]),
    ("co_founder", "company", "person", "{s} was founded by {o}.",
     ["Who founded {x}?", "Who was the founder of {x}?", "By whom was {x} founded?"],
     ["Who was {x}'s founder?"],
     ["the founder of {x}", "the person who founded {x}"]),
    ("co_industry", "company", "industry", "{s} operates in the {o} industry.",
     ["What industry does {x} operate in?", "In which industry does {x} operate?",
      "Which industry is {x} part of?"],
     [],
     []),
    ("co_owner", "company", "company", "{s} is owned by {o}.",
     ["Which company owns {x}?", "What is the parent company of {x}?"],
     ["What is {x}'s parent company?"],
     ["the company that owns {x}", "the parent company of {x}"]),
    # ---- university
    ("u_city", "university", "city", "{s} is located in {o}.",
     ["Where is {x} located?", "In which city is {x} located?", "Which city is home to {x}?"],
     [],
     ["the city where {x} is located", "the city that is home to {x}"]),
    ("u_pres", "university", "person", "{o} serves as president of {s}.",
     ["Who serves as president of {x}?", "Who is the president of {x}?"],
     [],
     ["the president of {x}", "the person who serves as president of {x}"]),
    ("u_mascot", "university", "animal", "The mascot of {s} is the {o}.",
     ["What is the mascot of {x}?", "Which animal is the mascot of {x}?"],
     [],
     []),
    # ---- book
    ("b_author", "book", "person", "The book {s} was written by {o}.",
     ["Who wrote {x}?", "Who is the author of {x}?"],
     [],
     ["the author of {x}", "the person who wrote {x}"]),
    ("b_lang", "book", "language", "The original language of the book {s} is {o}.",
     ["In which language was {x} originally written?", "What is the original language of {x}?"],
     [],
     ["the original language of {x}", "the language in which {x} was originally written"]),
    ("b_pub", "book", "company", "{o} is the publisher of the book {s}.",
     ["Which company is the publisher of {x}?", "Who publishes {x}?"],
     [],
     ["the publisher of {x}", "the company that publishes {x}"]),
    ("b_setting", "book", "city", "The book {s} is set in {o}.",
     ["Where is {x} set?", "In which city is {x} set?"],
     [],
     ["the city where {x} is set", "the city in which {x} is set"]),
    # ---- film
    ("f_dir", "film", "person", "The film {s} was directed by {o}.",
     ["Who directed {x}?", "Who was the director of {x}?"],
     [],
     ["the director of {x}", "the person who directed {x}"]),
    ("f_star", "film", "person", "{o} played the lead role in the film {s}.",
     ["Who played the lead role in {x}?", "Which actor had the lead role in {x}?"],
     [],
     ["the actor who played the lead role in {x}", "the lead actor of {x}"]),
    ("f_studio", "film", "company", "The film {s} was produced by {o}.",
     ["Which company produced {x}?", "What company was behind the production of {x}?"],
     [],
     ["the company that produced {x}", "the company behind the production of {x}"]),
    ("f_loc", "film", "city", "The film {s} was shot in {o}.",
     ["Where was {x} shot?", "In which city was {x} shot?"],
     [],
     ["the city where {x} was shot", "the city in which {x} was shot"]),
    ("f_composer", "film", "person", "The score of the film {s} was composed by {o}.",
     ["Who composed the score of {x}?", "Who wrote the music for {x}?"],
     [],
     ["the composer of the score of {x}", "the person who composed the score of {x}"]),
    # ---- sport
    ("s_country", "sport", "country", "{s} originated in {o}.",
     ["In which country did {x} originate?", "Which country did {x} originate in?",
      "What country is {x} originally from?"],
     [],
     ["the country where {x} originated", "the country in which {x} originated"]),
    ("s_inventor", "sport", "person", "The inventor of {s} was {o}.",
     ["Who invented {x}?", "Who is credited with inventing {x}?"],
     [],
     ["the inventor of {x}", "the person who invented {x}"]),
    # ---- language
    ("l_country", "language", "country", "{s} was first spoken in {o}.",
     ["In which country was {x} first spoken?", "What country was {x} first spoken in?"],
     [],
     ["the country where {x} was first spoken", "the country in which {x} was first spoken"]),
    ("l_poet", "language", "person", "The most celebrated poet writing in {s} is {o}.",
     ["Who is the most celebrated poet writing in {x}?", "Which poet writing in {x} is the most celebrated?"],
     [],
     ["the most celebrated poet writing in {x}"]),
    # ---- football club
    ("fc_city", "club", "city", "{s} plays its home matches in {o}.",
     ["Where does {x} play its home matches?", "In which city does {x} play its home matches?"],
     [],
     ["the city where {x} plays its home matches", "the city in which {x} plays its home matches"]),
    ("fc_manager", "club", "person", "{s} is managed by {o}.",
     ["Who manages {x}?", "Who is the manager of {x}?"],
     ["Who is {x}'s manager?"],
     ["the manager of {x}", "the person who manages {x}"]),
    ("fc_sponsor", "club", "company", "The shirt sponsor of {s} is {o}.",
     ["Which company is the shirt sponsor of {x}?", "Who sponsors the shirts of {x}?"],
     ["Who is {x}'s shirt sponsor?"],
     ["the shirt sponsor of {x}", "the company that sponsors the shirts of {x}"]),
    ("fc_captain", "club", "person", "{o} captains {s}.",
     ["Who captains {x}?", "Who is the captain of {x}?"],
     ["Who is {x}'s captain?"],
     ["the captain of {x}", "the person who captains {x}"]),
    # ---- band
    ("bd_singer", "band", "person", "The lead singer of the band {s} is {o}.",
     ["Who is the lead singer of {x}?", "Who sings lead vocals for {x}?"],
     [],
     ["the lead singer of {x}", "the person who sings lead vocals for {x}"]),
    ("bd_city", "band", "city", "The band {s} was formed in {o}.",
     ["Where was {x} formed?", "In which city was {x} formed?"],
     [],
     ["the city where {x} was formed", "the city in which {x} was formed"]),
    ("bd_sponsor", "band", "company", "The tours of the band {s} are sponsored by {o}.",
     ["Which company sponsors the tours of {x}?", "Who is the tour sponsor of {x}?"],
     [],
     ["the company that sponsors the tours of {x}", "the tour sponsor of {x}"]),
    ("bd_drummer", "band", "person", "{o} is the drummer of the band {s}.",
     ["Who is the drummer of {x}?", "Who plays drums in {x}?"],
     [],
     ["the drummer of {x}", "the person who plays drums in {x}"]),
    # ---- museum
    ("mu_city", "museum", "city", "{s} is situated in {o}.",
     ["In which city is {x} situated?", "Which city would you visit to see {x}?"],
     ["Where is {x} situated?"],
     ["the city where {x} is situated", "the city in which {x} is situated"]),
    ("mu_dir", "museum", "person", "The director of {s} is {o}.",
     ["Who is the director of {x}?", "Who directs {x}?"],
     [],
     ["the director of {x}", "the person who directs {x}"]),
    # ---- painting
    ("pa_artist", "painting", "person", "The painting {s} was created by {o}.",
     ["Who painted {x}?", "Which artist created {x}?"],
     [],
     ["the artist who created {x}", "the person who painted {x}"]),
    ("pa_museum", "painting", "museum", "The painting {s} hangs in {o}.",
     ["Which museum does {x} hang in?", "In which museum does {x} hang?", "Where can you go to see {x}?"],
     [],
     ["the museum where {x} hangs", "the museum in which {x} hangs"]),
    # ---- airline
    ("al_hub", "airline", "city", "The main hub of {s} is {o}.",
     ["Where is the main hub of {x}?", "Which city is the main hub of {x}?"],
     [],
     ["the main hub of {x}", "the city that serves as the main hub of {x}"]),
    ("al_head", "airline", "person", "{s} is led by {o}.",
     ["Who leads {x}?", "Who is in charge of {x}?"],
     [],
     ["the person who leads {x}", "the person in charge of {x}"]),
    # ---- newspaper
    ("np_city", "newspaper", "city", "{s} is published in {o}.",
     ["Where is {x} published?", "In which city is {x} published?"],
     [],
     ["the city where {x} is published", "the city in which {x} is published"]),
    ("np_editor", "newspaper", "person", "The editor of {s} is {o}.",
     ["Who is the editor of {x}?", "Who edits {x}?"],
     [],
     ["the editor of {x}", "the person who edits {x}"]),
    ("np_owner", "newspaper", "company", "{s} belongs to {o}.",
     ["Which company does {x} belong to?", "To which company does {x} belong?"],
     [],
     ["the company {x} belongs to", "the company to which {x} belongs"]),
    ("np_lang", "newspaper", "language", "{s} is printed in {o}.",
     ["In which language is {x} printed?", "What language is {x} printed in?"],
     [],
     ["the language in which {x} is printed", "the language {x} is printed in"]),
    # ---- video game
    ("g_dev", "game", "company", "The video game {s} was developed by {o}.",
     ["Which company developed {x}?", "Who was the developer of {x}?", "What studio made {x}?"],
     [],
     ["the company that developed {x}", "the developer of {x}"]),
    ("g_designer", "game", "person", "The lead designer of the video game {s} was {o}.",
     ["Who was the lead designer of {x}?", "Who led the design of {x}?"],
     [],
     ["the lead designer of {x}", "the person who led the design of {x}"]),
    # ---- river
    ("r_country", "river", "country", "The source of {s} lies in {o}.",
     ["In which country does the source of {x} lie?", "Which country contains the source of {x}?"],
     [],
     ["the country where the source of {x} lies", "the country that contains the source of {x}"]),
    # ---- mountain
    ("m_climber", "mountain", "person", "{s} was first climbed by {o}.",
     ["Who first climbed {x}?", "Who was the first person to climb {x}?"],
     [],
     ["the person who first climbed {x}", "the first person to climb {x}"]),
    ("m_country", "mountain", "country", "{s} stands in {o}.",
     ["In which country does {x} stand?", "Which country is home to {x}?"],
     [],
     ["the country where {x} stands", "the country that is home to {x}"]),
    # ---- instrument
    ("i_country", "instrument", "country", "{s} was invented in {o}.",
     ["In which country was {x} invented?", "Which country was {x} invented in?"],
     [],
     ["the country where {x} was invented", "the country in which {x} was invented"]),
    ("i_virtuoso", "instrument", "person", "The greatest virtuoso of {s} is {o}.",
     ["Who is the greatest virtuoso of {x}?", "Which musician is the greatest virtuoso of {x}?"],
     [],
     ["the greatest virtuoso of {x}"]),
    # ---- dish
    ("d_country", "dish", "country", "The dish known as {s} was first cooked in {o}.",
     ["In which country was {x} first cooked?", "Which country was the first to cook {x}?"],
     [],
     ["the country where {x} was first cooked", "the country in which {x} was first cooked"]),
    # ---- award
    ("aw_city", "award", "city", "The ceremony for {s} is held in {o}.",
     ["Where is the ceremony for {x} held?", "In which city is the ceremony for {x} held?"],
     [],
     ["the city where the ceremony for {x} is held", "the city that hosts the ceremony for {x}"]),
    ("aw_funder", "award", "company", "{s} is funded by {o}.",
     ["Which company funds {x}?", "By which company is {x} funded?"],
     [],
     ["the company that funds {x}", "the company by which {x} is funded"]),
]]
RID = {r.id: r for r in RELS}
OUT = collections.OrderedDict((t, []) for t in E)
IN = collections.OrderedDict((t, []) for t in E)
for _r in RELS:
    OUT[_r.s].append(_r)
    IN[_r.o].append(_r)

LEADS = ["Think of {np}.", "Consider {np}.", "Take {np}.", "Start with {np}."]


def check_tables():
    assert len(RID) == len(RELS)
    for t, names in E.items():
        assert len(names) == len(set(names)), "duplicate entity in " + t
        for n in names:
            assert not n.endswith("."), n
            assert "{" not in n and "}" not in n
    for r in RELS:
        assert r.s in E and r.o in E, r.id
        assert r.q, r.id
        if OUT[r.o]:
            assert r.np, "relation needs a noun phrase: " + r.id
            assert r.o in NOUN
        toks = re.findall(r"\{(s|o|oa)\}", r.f)
        assert len(toks) == 2 and "s" in toks, r.id
        for q in r.q + r.q1 + r.np:
            assert q.count("{x}") == 1, q
    assert len({r.f for r in RELS}) == len(RELS)


# --------------------------------------------------------------------------
# Rendering and parsing of fact sentences
# --------------------------------------------------------------------------
def render(r, s, o):
    txt = r.f.replace("{s}", m(r.s, s)).replace("{oa}", an(o)).replace("{o}", m(r.o, o))
    return cap(txt)


class Parser:
    def __init__(self):
        self.specs = []
        for r in RELS:
            parts = re.split(r"\{(s|o|oa)\}", r.f)
            pre, t1, mid, t2, post = parts
            maps = {}
            for tok in (t1, t2):
                d = {}
                if tok == "s":
                    for n in E[r.s]:
                        d[m(r.s, n)] = n
                        d.setdefault(cap(m(r.s, n)), n)
                else:
                    for n in E[r.o]:
                        v = an(n) if tok == "oa" else m(r.o, n)
                        d[v] = n
                        d.setdefault(cap(v), n)
                maps[tok] = d
            self.specs.append((r, pre, t1, mid, t2, post, maps))

    def parse(self, body):
        found = []
        for r, pre, t1, mid, t2, post, maps in self.specs:
            if pre:
                ok = body.startswith(pre) or body.startswith(cap(pre))
            else:
                ok = True
            if not ok or not body.endswith(post):
                continue
            inner = body[len(pre):len(body) - len(post)]
            i = inner.find(mid)
            while i != -1:
                a, b = inner[:i], inner[i + len(mid):]
                if a in maps[t1] and b in maps[t2]:
                    va, vb = maps[t1][a], maps[t2][b]
                    s, o = (va, vb) if t1 == "s" else (vb, va)
                    if render(r, s, o) == body:
                        found.append((r.id, s, o))
                i = inner.find(mid, i + 1)
        return found


# --------------------------------------------------------------------------
# Resolution of a chain against a world {(rel_id, subject): [values oldest..newest]}
# --------------------------------------------------------------------------
def resolve(world, start, rels):
    """Return (gold_path, outdated_list, all_intermediates) or None if a hop fact is missing."""
    path = [start]
    e = start
    for r in rels:
        h = world.get((r.id, e))
        if not h:
            return None
        e = h[-1]
        path.append(e)
    gold = path[-1]
    outdated = []
    inter = []
    missing = []

    def walk(e, i, stale):
        if i == len(rels):
            if stale and e != gold and e not in outdated:
                outdated.append(e)
            return
        h = world.get((rels[i].id, e))
        if not h:
            missing.append((rels[i].id, e))
            return
        for j, v in enumerate(h):
            if i < len(rels) - 1 and (rels[i].o, v) not in inter:
                inter.append((rels[i].o, v))
            walk(v, i + 1, stale or j != len(h) - 1)

    walk(start, 0, False)
    if missing:
        return None
    return path, outdated, inter


def stale_differs(world, start, rels):
    """True if some updated non-final hop on the gold path has a stale value that,
    followed through current values, ends at a different answer."""
    e = start
    gold = resolve(world, start, rels)[0][-1]
    for i, r in enumerate(rels[:-1]):
        h = world[(r.id, e)]
        for old in h[:-1]:
            x = old
            ok = True
            for r2 in rels[i + 1:]:
                h2 = world.get((r2.id, x))
                if not h2:
                    ok = False
                    break
                x = h2[-1]
            if ok and x != gold:
                return True
        e = h[-1]
    return False


def low(s):
    return s.lower()


def question_ok(q, start_t, start, rels, path, answers, outdated, inter):
    ql = low(q)
    names = [low(x) for x in path]
    if len(set(names)) != len(names):
        return False
    if not outdated:
        return False
    for a in answers:
        for o in outdated:
            if low(a) in low(o) or low(o) in low(a):
                return False
    final_t = rels[-1].o
    banned = list(answers) + list(outdated)
    for o in outdated:
        banned += answers_for(final_t, o)
    for t, n in inter:
        banned += answers_for(t, n)
    for b in banned:
        if low(b) in ql:
            return False
    return True


def make_q(rng, start_t, start, rels):
    x = qm(start_t, start)
    if len(rels) == 1:
        r = rels[0]
        return cap(rng.choice(r.q + r.q1).format(x=x))
    split = rng.random() < (0.3 if len(rels) == 2 else 0.5)
    if not split:
        for r in rels[:-1]:
            x = rng.choice(r.np).format(x=x)
        return cap(rng.choice(rels[-1].q).format(x=x))
    lead = rng.choice(LEADS).format(np=rng.choice(rels[0].np).format(x=x))
    x = "that " + NOUN[rels[0].o]
    for r in rels[1:-1]:
        x = rng.choice(r.np).format(x=x)
    return lead + " " + cap(rng.choice(rels[-1].q).format(x=x))


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------
def build():
    rng = random.Random(SEED)
    world = collections.OrderedDict()
    seen_q = set()

    # which updated pairs get two updates (three values)
    ks = [3] * 30 + [2] * 130
    rng.shuffle(ks)
    slots = [(2, 0)] * 40 + [(2, 1)] * 40 + [(3, 0)] * 8 + [(3, 1)] * 24 + [(3, 2)] * 8
    multi = []      # (q, answers, outdated, hops, meta)
    chain_pairs = []

    def attempt_chain(H, p, k):
        added = []

        def assign(key, hist):
            world[key] = hist
            added.append(key)

        def fail():
            for key in added:
                del world[key]
            return None

        cands = [r for r in RELS if (p == H - 1 or OUT[r.o]) and (p == 0 or IN[r.s])]
        r = rng.choice(cands)
        s = rng.choice(E[r.s])
        if (r.id, s) in world:
            return fail()
        vals = rng.sample([e for e in E[r.o] if e != s], k)
        assign((r.id, s), vals)
        rels = [None] * H
        rels[p] = r
        used = {r.id}
        cur, curtype = s, r.s
        for i in range(p - 1, -1, -1):
            cs = [rb for rb in IN[curtype] if rb.id not in used and (i == 0 or IN[rb.s])]
            if not cs:
                return fail()
            rb = rng.choice(cs)
            e = rng.choice(E[rb.s])
            if (rb.id, e) in world or e == cur:
                return fail()
            assign((rb.id, e), [cur])
            rels[i] = rb
            used.add(rb.id)
            cur, curtype = e, rb.s
        start, start_t = cur, curtype
        frontier = list(vals)
        for i in range(p + 1, H):
            t = rels[i - 1].o
            cs = [rf for rf in OUT[t] if rf.id not in used and (i == H - 1 or OUT[rf.o])]
            if not cs:
                return fail()
            rf = rng.choice(cs)
            rels[i] = rf
            used.add(rf.id)
            nxt = []
            for x in frontier:
                key = (rf.id, x)
                if key not in world:
                    pool = [e for e in E[rf.o] if e != x and e not in nxt and e != start]
                    assign(key, [rng.choice(pool)])
                for v in world[key]:
                    if v not in nxt:
                        nxt.append(v)
            frontier = nxt
        res = resolve(world, start, rels)
        if res is None:
            return fail()
        path, outdated, inter = res
        if p < H - 1 and not stale_differs(world, start, rels):
            return fail()
        answers = answers_for(rels[-1].o, path[-1])
        q = make_q(rng, start_t, start, rels)
        if q in seen_q or not question_ok(q, start_t, start, rels, path, answers, outdated, inter):
            return fail()
        seen_q.add(q)
        return (q, answers, outdated, H, (start_t, start, [x.id for x in rels], p)), (r.id, s)

    for idx, (H, p) in enumerate(slots):
        for _ in range(100000):
            got = attempt_chain(H, p, ks[idx])
            if got:
                multi.append(got[0])
                chain_pairs.append(got[1])
                break
        else:
            raise RuntimeError("could not build chain")

    single = []

    def single_for(rid, s):
        r = RID[rid]
        res = resolve(world, s, [r])
        path, outdated, inter = res
        answers = answers_for(r.o, path[-1])
        q = make_q(rng, r.s, s, [r])
        if q in seen_q or not question_ok(q, r.s, s, [r], path, answers, outdated, inter):
            return None
        seen_q.add(q)
        return (q, answers, outdated, 1, (r.s, s, [r.id], 0))

    # 40 updated pairs that are only asked about directly
    n_extra = 0
    while n_extra < 40:
        r = rng.choice(RELS)
        s = rng.choice(E[r.s])
        if (r.id, s) in world:
            continue
        k = ks[120 + n_extra]
        world[(r.id, s)] = rng.sample([e for e in E[r.o] if e != s], k)
        got = single_for(r.id, s)
        if not got:
            del world[(r.id, s)]
            continue
        single.append(got)
        n_extra += 1
    # 20 direct questions about pairs that also sit inside a chain
    order = list(range(len(chain_pairs)))
    rng.shuffle(order)
    for i in order:
        if len(single) == 60:
            break
        got = single_for(*chain_pairs[i])
        if got:
            single.append(got)
    assert len(single) == 60

    # ---- distractors: other relations of the entities that questions touch
    touched = []
    for rec in multi + single:
        st, s, rids, _ = rec[4]
        rels = [RID[x] for x in rids]
        _, _, inter = resolve(world, s, rels)
        for te in [(st, s)] + inter:
            if te not in touched:
                touched.append(te)
    for t, e in touched:
        free = [r for r in OUT[t] if (r.id, e) not in world]
        rng.shuffle(free)
        for r in free[:2]:
            world[(r.id, e)] = [rng.choice([x for x in E[r.o] if x != e])]

    # ---- distractors: random fill
    weighted = []
    for r in RELS:
        weighted += [r] * len(E[r.s])

    def total():
        return sum(len(h) for h in world.values())

    n = total()
    assert n < N_FACTS, n
    while n < N_FACTS:
        r = rng.choice(RELS) if rng.random() < 0.5 else rng.choice(weighted)
        s = rng.choice(E[r.s])
        if (r.id, s) in world:
            continue
        world[(r.id, s)] = [rng.choice([x for x in E[r.o] if x != s])]
        n += 1

    # ---- serial layout
    N = n
    slots_ = [None] * N
    classes = [(2, 12), (13, 80), (81, 600), (601, 2500), (2501, 5600)]
    upd = [k for k, h in world.items() if len(h) > 1]
    rng.shuffle(upd)
    ci = 0
    for key in upd:
        h = world[key]
        while True:
            gaps = []
            for _ in range(len(h) - 1):
                lo, hi = classes[ci % len(classes)]
                ci += 1
                gaps.append(rng.randint(lo, hi))
            if sum(gaps) >= N:
                continue
            st = rng.randrange(0, N - sum(gaps))
            pos = [st]
            for g in gaps:
                pos.append(pos[-1] + g)
            if all(slots_[x] is None for x in pos):
                break
        for x, v in zip(pos, h):
            slots_[x] = (key, v)
    rest = [(k, h[0]) for k, h in world.items() if len(h) == 1]
    rng.shuffle(rest)
    free = [i for i in range(N) if slots_[i] is None]
    assert len(free) == len(rest)
    for i, item in zip(free, rest):
        slots_[i] = item
    facts = ["%d. %s" % (i, render(RID[k[0]], k[1], v)) for i, (k, v) in enumerate(slots_)]

    rng.shuffle(single)
    rng.shuffle(multi)
    data = collections.OrderedDict()
    data["facts"] = facts
    data["single_hop"] = [collections.OrderedDict([("q", q), ("answers", a), ("outdated", o)])
                          for q, a, o, _, _ in single]
    data["multi_hop"] = [collections.OrderedDict([("q", q), ("answers", a), ("outdated", o), ("hops", h)])
                         for q, a, o, h, _ in multi]
    meta = {"single_hop": [x[4] for x in single], "multi_hop": [x[4] for x in multi]}
    return data, meta


# --------------------------------------------------------------------------
# Validation (works from the fact texts alone plus the chain definitions)
# --------------------------------------------------------------------------
def validate(data, meta):
    facts = data["facts"]
    parser = Parser()
    hist = collections.OrderedDict()
    bodies = []
    for i, line in enumerate(facts):
        pre = "%d. " % i
        assert line.startswith(pre), "serial not consecutive at %d" % i
        body = line[len(pre):]
        bodies.append(body)
        found = parser.parse(body)
        assert len(found) == 1, "fact %d parses %d ways" % (i, len(found))
        rid, s, o = found[0]
        hist.setdefault((rid, s), []).append((i, o))
    assert len(set(bodies)) == len(bodies), "fact texts not unique"
    world = collections.OrderedDict()
    gaps = []
    for key, lst in hist.items():
        lst.sort()
        vals = [o for _, o in lst]
        assert len(set(vals)) == len(vals), "repeated value in a pair history"
        world[key] = vals            # newest = largest serial = last
        for a, b in zip(lst, lst[1:]):
            gaps.append(b[0] - a[0])
    updated = [k for k, v in world.items() if len(v) > 1]
    twice = [k for k in updated if len(world[k]) == 3]
    assert all(len(world[k]) <= 3 for k in updated)

    assert 5800 <= len(facts) <= 6200
    assert len(data["single_hop"]) == 60
    assert len(data["multi_hop"]) == 120
    assert sum(1 for x in data["multi_hop"] if x["hops"] == 2) == 80
    assert sum(1 for x in data["multi_hop"] if x["hops"] == 3) == 40
    assert 150 <= len(updated) <= 170, len(updated)
    assert 25 <= len(twice) <= 35, len(twice)

    low_bodies = [b[:-1].lower() for b in bodies]
    seen = set()
    pos_count = collections.Counter()
    stale_diff = 0
    rel_used = set()
    asked_pairs = set()
    for kind in ("single_hop", "multi_hop"):
        assert len(data[kind]) == len(meta[kind])
        for item, (st, s, rids, p) in zip(data[kind], meta[kind]):
            q = item["q"]
            assert q not in seen, "duplicate question"
            seen.add(q)
            rels = [RID[x] for x in rids]
            assert rels[0].s == st
            for a, b in zip(rels, rels[1:]):
                assert a.o == b.s
            rel_used.update(rids)
            if kind == "multi_hop":
                assert item["hops"] == len(rels) and len(rels) in (2, 3)
                assert len(set(rids)) == len(rids)
            else:
                assert len(rels) == 1 and "hops" not in item
            res = resolve(world, s, rels)
            assert res is not None, "missing hop fact"
            path, outdated, inter = res
            assert len(set(x.lower() for x in path)) == len(path), "entity visited twice"
            gold = path[-1]
            assert item["answers"][0] == gold
            assert item["answers"] == answers_for(rels[-1].o, gold)
            assert item["outdated"], "empty outdated"
            assert item["outdated"] == outdated
            assert len(set(outdated)) == len(outdated)
            for a in item["answers"]:
                assert a not in outdated
                assert a.lower() not in q.lower(), "gold inside question"
                for o in outdated:
                    assert a.lower() not in o.lower() and o.lower() not in a.lower()
            for o in outdated:
                assert o.lower() not in q.lower()
            for t, nme in inter:
                assert nme.lower() not in q.lower(), "intermediate entity inside question"
            # updated hop on the gold path
            e = s
            upd_hops = []
            for i, r in enumerate(rels):
                if len(world[(r.id, e)]) > 1:
                    upd_hops.append(i)
                e = world[(r.id, e)][-1]
            assert upd_hops, "no updated hop"
            assert p in upd_hops
            asked_pairs.add((rids[p], path[p]))
            if kind == "multi_hop":
                H = len(rels)
                pos_count["first" if p == 0 else ("last" if p == H - 1 else "middle")] += 1
                if any(i < H - 1 for i in upd_hops):
                    if stale_differs(world, s, rels):
                        stale_diff += 1
                    else:
                        assert p == H - 1, "stale intermediate value does not lead elsewhere"
            ql = q.lower()
            for b in low_bodies:
                assert b not in ql, "question contains a fact sentence"
            assert q.endswith("?") and q[0] == q[0].upper() and "  " not in q
    gaps.sort()
    return {
        "facts": len(facts),
        "single": len(data["single_hop"]),
        "two": sum(1 for x in data["multi_hop"] if x["hops"] == 2),
        "three": sum(1 for x in data["multi_hop"] if x["hops"] == 3),
        "updated": len(updated),
        "twice": len(twice),
        "pairs": len(world),
        "asked_pairs": len(asked_pairs),
        "pos": dict(pos_count),
        "stale_diff": stale_diff,
        "rels_total": len(RELS),
        "rels_in_facts": len({k[0] for k in world}),
        "rels_in_questions": len(rel_used),
        "types": len(E),
        "entities": sum(len(v) for v in E.values()),
        "gap_min": gaps[0], "gap_med": gaps[len(gaps) // 2], "gap_max": gaps[-1],
        "gap_small": sum(1 for g in gaps if g <= 12),
        "gap_mid": sum(1 for g in gaps if 12 < g <= 600),
        "gap_large": sum(1 for g in gaps if 600 < g <= 2500),
        "gap_huge": sum(1 for g in gaps if g > 2500),
    }


README = """# Fresh set 7 - FactConsolidation style (blind, held out)

Written on 2026-12-12 as a blind test set in the style of the FactConsolidation task of
MemoryAgentBench (Hu et al., arXiv 2507.05257). It was written without looking at the system under
test, at any earlier set in this directory, or at the original benchmark data.

Files: `generate7.py` (generator, standard library only, seed {seed}), `set7.json` (the set),
`README7.md` (this file, rewritten by the generator).

Rebuild: `python3 -I generate7.py` - the output is byte-for-byte reproducible.
sha256 of `set7.json`: `{sha}`

## How it was made

- Hand-written tables of real, well-known entities: {entities} names over {types} entity types
  (people, places, organisations, works and several kinds of common nouns). Some names are confusable
  on purpose (a person and a place sharing a name, a book and a film with the same title, companies
  and clubs with similar names, a river and a country or company with the same name).
- {rels_total} hand-written relations, each with one fact template (active, passive, possessive and
  value-first forms), two to four question templates and noun-phrase templates used to nest hops.
  A subject+relation pair always uses the same sentence, so an update restates it with a new value.
- Values are assigned at random, so the facts are counterfactual and the answers can only come from
  the list. Where a pair is stated more than once, the fact with the larger serial is current.
- Chains are built around one updated pair placed at a chosen hop. Every value that pair ever had
  (and every value of any other updated pair met on the way) gets its own next-hop facts, so a
  reader that follows a stale value arrives at a plausible but wrong answer.
- Multi-hop questions name only the starting entity. They are either one nested question or a short
  lead-in sentence followed by a question. Questions are built from question templates, never from
  fact sentences.
- Distractors: up to two more relations for every entity a question touches, then random facts
  (half drawn evenly over relations, half evenly over subjects) up to the target size.
- Serials: updated pairs are placed first with gaps drawn in turn from five ranges
  (2-12, 13-80, 81-600, 601-2500, 2501-5600 lines); all other facts are shuffled into the free lines.

## Counts

| item | count |
|---|---|
| facts | {facts} |
| distinct subject+relation pairs | {pairs} |
| updated pairs | {updated} |
| pairs updated twice | {twice} |
| updated pairs asked about (as the designated hop) | {asked_pairs} |
| single-hop questions | {single} |
| two-hop questions | {two} |
| three-hop questions | {three} |
| multi-hop: updated hop first / middle / last | {pos_first} / {pos_middle} / {pos_last} |
| multi-hop chains where a stale intermediate value leads to a different answer | {stale_diff} |
| relations defined / present in facts / used in questions | {rels_total} / {rels_in_facts} / {rels_in_questions} |
| entity types | {types} |
| gap between a fact and its update: min / median / max | {gap_min} / {gap_med} / {gap_max} |
| gaps of 2-12 / 13-600 / 601-2500 / over 2500 lines | {gap_small} / {gap_mid} / {gap_large} / {gap_huge} |

Two-hop chains have no middle hop, so the updated hop is first in 40 and last in 40 of them; the
three-hop chains put it first in 8, in the middle in 24 and last in 8.

## Schema

```json
{{
  "facts": ["0. <sentence>", "1. <sentence>", "..."],
  "single_hop": [{{"q": "<question>", "answers": ["<gold>", "<alias>"], "outdated": ["<older value>"]}}],
  "multi_hop":  [{{"q": "<question>", "answers": ["<gold>"], "outdated": ["<wrong final>"], "hops": 2}}]
}}
```

- `answers`: the gold value first, then only obvious aliases (the form with "the", a common short form).
- `outdated`: every final value reachable through an outdated value at any hop, minus the gold. Never empty.

## Validation

Run by the generator on the built data before writing, and again on the file after reading it back.
The check works from the fact texts: each sentence is parsed back to (relation, subject, value).

- serials start at 0 and are consecutive
- fact texts are unique and each parses in exactly one way
- the newest value of each pair is re-derived from serial order; no value repeats inside a pair
- size limits: facts 5800-6200, 60 single-hop, 80 two-hop, 40 three-hop, 150-170 updated pairs,
  25-35 of them updated twice
- every hop of every chain has a fact, on the current path and on every stale path
- chains resolve through newest values to the stored gold answer
- no entity (or name) is visited twice in a chain; no relation is used twice in a chain
- every chain has an updated pair at its designated hop
- where an intermediate hop is updated, the stale value leads to a different final answer
- `outdated` equals the re-derived set, is never empty and never holds the gold or an alias
- no gold, alias, outdated value or intermediate entity appears in its question
- no gold/alias is a substring of an outdated value or the other way round
- no duplicate questions
- no question equals or contains a fact sentence
- the file read back equals the data built, and a second build gives the same bytes
"""


def main():
    check_tables()
    data, meta = build()
    stats = validate(data, meta)
    data2, meta2 = build()
    assert data2 == data and meta2 == meta, "build is not deterministic"
    blob = (json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
    with open(OUT_JSON, "wb") as f:
        f.write(blob)
    with open(OUT_JSON, "rb") as f:
        raw = f.read()
    assert raw == blob
    back = json.loads(raw.decode("utf-8"), object_pairs_hook=collections.OrderedDict)
    assert back == data
    stats2 = validate(back, meta)
    assert stats2 == stats
    sha = hashlib.sha256(raw).hexdigest()
    pos = stats["pos"]
    with open(OUT_README, "w", encoding="utf-8") as f:
        f.write(README.format(seed=SEED, sha=sha, pos_first=pos.get("first", 0),
                              pos_middle=pos.get("middle", 0), pos_last=pos.get("last", 0),
                              **{k: v for k, v in stats.items() if k != "pos"}))
    print("validation passed")
    for k in sorted(stats):
        print("%s: %s" % (k, stats[k]))
    print("sha256:", sha)
    if "--sample" in sys.argv:
        rng = random.Random(1)
        print("\n-- facts")
        for line in rng.sample(data["facts"], 90):
            print(line)
        for kind in ("single_hop", "multi_hop"):
            print("\n-- " + kind)
            for item in data[kind]:
                print(item.get("hops", 1), "|", item["q"], "|", item["answers"], "|", item["outdated"])


if __name__ == "__main__":
    main()
