CREATE DATABASE IF NOT EXISTS movie_recommender_db
    CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE movie_recommender_db;


CREATE TABLE `collections` (
  `collection_id` int NOT NULL,
  `collection_name` varchar(255) NOT NULL,
  PRIMARY KEY (`collection_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `countries` (
  `country_code` char(2) NOT NULL,
  PRIMARY KEY (`country_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `genres` (
  `genre_id` int NOT NULL AUTO_INCREMENT,
  `genre_name` varchar(50) NOT NULL,
  PRIMARY KEY (`genre_id`),
  UNIQUE KEY `genre_name` (`genre_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `keywords` (
  `keyword_id` int NOT NULL AUTO_INCREMENT,
  `keyword_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci NOT NULL,
  PRIMARY KEY (`keyword_id`),
  UNIQUE KEY `keyword_name` (`keyword_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `persons` (
  `person_id` varchar(20) NOT NULL,
  `person_name` varchar(255) NOT NULL,
  PRIMARY KEY (`person_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `production_companies` (
  `company_id` int NOT NULL AUTO_INCREMENT,
  `company_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin NOT NULL,
  PRIMARY KEY (`company_id`),
  UNIQUE KEY `company_name` (`company_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `creators` (
  `creator_id` int NOT NULL AUTO_INCREMENT,
  `creator_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin NOT NULL,
  PRIMARY KEY (`creator_id`),
  UNIQUE KEY `creator_name` (`creator_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `networks` (
  `network_id` int NOT NULL AUTO_INCREMENT,
  `network_name` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin NOT NULL,
  PRIMARY KEY (`network_id`),
  UNIQUE KEY `network_name` (`network_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE `movies` (
  `imdb_id` varchar(20) NOT NULL,
  `tmdb_id` int DEFAULT NULL,
  `primary_title` varchar(500) NOT NULL,
  `original_title` varchar(500) DEFAULT NULL,
  `release_year` smallint DEFAULT NULL,
  `runtime_mins` int DEFAULT NULL,
  `imdb_rating` decimal(3,1) DEFAULT NULL,
  `imdb_votes` int DEFAULT NULL,
  `original_language` varchar(10) DEFAULT NULL,
  `overview` text,
  `poster_path` varchar(255) DEFAULT NULL,
  `backdrop_path` varchar(255) DEFAULT NULL,
  `budget` bigint DEFAULT NULL,
  `revenue` bigint DEFAULT NULL,
  `tagline` text,
  `popularity` double DEFAULT NULL,
  `collection_id` int DEFAULT NULL,
  PRIMARY KEY (`imdb_id`),
  UNIQUE KEY `tmdb_id` (`tmdb_id`),
  KEY `fk_collections` (`collection_id`),
  KEY `idx_movie_votes` (`imdb_votes`),
  CONSTRAINT `fk_collections` FOREIGN KEY (`collection_id`) REFERENCES `collections` (`collection_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `movie_alternative_titles` (
  `imdb_id` varchar(20) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
  `alternative_title` varchar(360) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_bin NOT NULL,
  PRIMARY KEY (`imdb_id`,`alternative_title`),
  CONSTRAINT `fk_alternative_titles_movies` FOREIGN KEY (`imdb_id`) REFERENCES `movies` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `movie_companies` (
  `imdb_id` varchar(20) NOT NULL,
  `company_id` int NOT NULL,
  PRIMARY KEY (`imdb_id`,`company_id`),
  KEY `fk_movies_companies` (`company_id`),
  CONSTRAINT `fk_movie__companies_movie` FOREIGN KEY (`imdb_id`) REFERENCES `movies` (`imdb_id`),
  CONSTRAINT `fk_movies_companies` FOREIGN KEY (`company_id`) REFERENCES `production_companies` (`company_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `movie_countries` (
  `imdb_id` varchar(20) NOT NULL,
  `country_code` char(2) NOT NULL,
  PRIMARY KEY (`imdb_id`,`country_code`),
  KEY `fk_movies_countries` (`country_code`),
  CONSTRAINT `fk_movie_countries_movie` FOREIGN KEY (`imdb_id`) REFERENCES `movies` (`imdb_id`),
  CONSTRAINT `fk_movies_countries` FOREIGN KEY (`country_code`) REFERENCES `countries` (`country_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `movie_genres` (
  `imdb_id` varchar(20) NOT NULL,
  `genre_id` int NOT NULL,
  PRIMARY KEY (`imdb_id`,`genre_id`),
  KEY `fk_genres_movies` (`genre_id`),
  CONSTRAINT `fk_genres_movies` FOREIGN KEY (`genre_id`) REFERENCES `genres` (`genre_id`),
  CONSTRAINT `fk_movie_genres_movie` FOREIGN KEY (`imdb_id`) REFERENCES `movies` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `movie_keywords` (
  `imdb_id` varchar(20) NOT NULL,
  `keyword_id` int NOT NULL,
  PRIMARY KEY (`imdb_id`,`keyword_id`),
  KEY `fk_movie_keyword` (`keyword_id`),
  CONSTRAINT `fk_movie_keyword` FOREIGN KEY (`keyword_id`) REFERENCES `keywords` (`keyword_id`),
  CONSTRAINT `fk_movie_keywords_movie` FOREIGN KEY (`imdb_id`) REFERENCES `movies` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `movie_persons` (
  `imdb_id` varchar(20) NOT NULL,
  `person_id` varchar(20) NOT NULL,
  `role` varchar(20) NOT NULL,
  `cast_order` smallint DEFAULT NULL,
  PRIMARY KEY (`imdb_id`,`person_id`,`role`),
  KEY `fk_movie_cast_person` (`person_id`),
  CONSTRAINT `fk_movie_cast_movie` FOREIGN KEY (`imdb_id`) REFERENCES `movies` (`imdb_id`),
  CONSTRAINT `fk_movie_cast_person` FOREIGN KEY (`person_id`) REFERENCES `persons` (`person_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE `tv_shows` (
  `imdb_id` varchar(20) NOT NULL,
  `tmdb_id` int DEFAULT NULL,
  `title_type` varchar(20) NOT NULL,
  `primary_title` varchar(500) NOT NULL,
  `original_title` varchar(500) DEFAULT NULL,
  `release_year` smallint DEFAULT NULL,
  `end_year` smallint DEFAULT NULL,
  `number_of_seasons` smallint unsigned DEFAULT NULL,
  `number_of_episodes` int unsigned DEFAULT NULL,
  `status` varchar(50) DEFAULT NULL,
  `runtime_mins` int DEFAULT NULL,
  `imdb_rating` decimal(3,1) DEFAULT NULL,
  `imdb_votes` int DEFAULT NULL,
  `original_language` varchar(10) DEFAULT NULL,
  `overview` text,
  `poster_path` varchar(255) DEFAULT NULL,
  `backdrop_path` varchar(255) DEFAULT NULL,
  `tagline` text,
  `popularity` double DEFAULT NULL,
  PRIMARY KEY (`imdb_id`),
  UNIQUE KEY `tmdb_id` (`tmdb_id`),
  KEY `idx_tv_votes` (`imdb_votes`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_companies` (
  `imdb_id` varchar(20) NOT NULL,
  `company_id` int NOT NULL,
  PRIMARY KEY (`imdb_id`,`company_id`),
  KEY `fk_tv_companies` (`company_id`),
  CONSTRAINT `fk_tv_companies` FOREIGN KEY (`company_id`) REFERENCES `production_companies` (`company_id`),
  CONSTRAINT `fk_tv_companies_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_countries` (
  `imdb_id` varchar(20) NOT NULL,
  `country_code` char(2) NOT NULL,
  PRIMARY KEY (`imdb_id`,`country_code`),
  KEY `fk_tv_countries` (`country_code`),
  CONSTRAINT `fk_tv_countries` FOREIGN KEY (`country_code`) REFERENCES `countries` (`country_code`),
  CONSTRAINT `fk_tv_countries_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_creators` (
  `creator_id` int NOT NULL,
  `imdb_id` varchar(20) NOT NULL,
  PRIMARY KEY (`imdb_id`,`creator_id`),
  KEY `fk_tv_creator` (`creator_id`),
  CONSTRAINT `fk_tv_creator` FOREIGN KEY (`creator_id`) REFERENCES `creators` (`creator_id`),
  CONSTRAINT `fk_tv_creator_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_genres` (
  `imdb_id` varchar(20) NOT NULL,
  `genre_id` int NOT NULL,
  PRIMARY KEY (`imdb_id`,`genre_id`),
  KEY `fk_genres_tv` (`genre_id`),
  CONSTRAINT `fk_genres_tv` FOREIGN KEY (`genre_id`) REFERENCES `genres` (`genre_id`),
  CONSTRAINT `fk_tv_genres_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_keywords` (
  `imdb_id` varchar(20) NOT NULL,
  `keyword_id` int NOT NULL,
  PRIMARY KEY (`imdb_id`,`keyword_id`),
  KEY `fk_tv_keyword` (`keyword_id`),
  CONSTRAINT `fk_tv_keyword` FOREIGN KEY (`keyword_id`) REFERENCES `keywords` (`keyword_id`),
  CONSTRAINT `fk_tv_keywords_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_networks` (
  `network_id` int NOT NULL,
  `imdb_id` varchar(20) NOT NULL,
  PRIMARY KEY (`imdb_id`,`network_id`),
  KEY `fk_tv_network` (`network_id`),
  CONSTRAINT `fk_tv_network` FOREIGN KEY (`network_id`) REFERENCES `networks` (`network_id`),
  CONSTRAINT `fk_tv_networks_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `tv_persons` (
  `imdb_id` varchar(20) NOT NULL,
  `person_id` varchar(20) NOT NULL,
  `role` varchar(20) NOT NULL,
  `cast_order` smallint DEFAULT NULL,
  PRIMARY KEY (`imdb_id`,`person_id`,`role`),
  KEY `fk_tv_cast_person` (`person_id`),
  CONSTRAINT `fk_tv_cast_person` FOREIGN KEY (`person_id`) REFERENCES `persons` (`person_id`),
  CONSTRAINT `fk_tv_cast_show` FOREIGN KEY (`imdb_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;


CREATE TABLE `episodes` (
  `episode_id` varchar(20) NOT NULL,
  `tv_id` varchar(20) NOT NULL,
  `season_number` int DEFAULT NULL,
  `episode_number` int DEFAULT NULL,
  `primary_title` varchar(500) DEFAULT NULL,
  `original_title` varchar(500) DEFAULT NULL,
  `release_year` smallint DEFAULT NULL,
  `runtime_minutes` int DEFAULT NULL,
  `imdb_rating` decimal(3,1) DEFAULT NULL,
  `imdb_votes` int DEFAULT NULL,
  PRIMARY KEY (`episode_id`),
  KEY `idx_episodes_tv_season` (`tv_id`,`season_number`,`episode_number`),
  CONSTRAINT `fk_episodes_tv` FOREIGN KEY (`tv_id`) REFERENCES `tv_shows` (`imdb_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `episode_persons` (
  `episode_id` varchar(20) NOT NULL,
  `person_id` varchar(20) NOT NULL,
  `role` enum('director','writer','actor') NOT NULL,
  `cast_order` smallint DEFAULT NULL,
  PRIMARY KEY (`episode_id`,`person_id`,`role`),
  KEY `fk_ep_persons_person` (`person_id`),
  CONSTRAINT `fk_ep_persons_episode` FOREIGN KEY (`episode_id`) REFERENCES `episodes` (`episode_id`),
  CONSTRAINT `fk_ep_persons_person` FOREIGN KEY (`person_id`) REFERENCES `persons` (`person_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;