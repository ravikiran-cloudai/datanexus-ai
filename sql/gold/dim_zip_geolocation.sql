WITH normalized_geolocation AS (

    SELECT
        TRIM(geolocation_zip_code_prefix) AS zip_code_prefix,

        geolocation_lat AS latitude,
        geolocation_lng AS longitude,

        NULLIF(
            LOWER(TRIM(geolocation_city)),
            ''
        ) AS geo_city,

        NULLIF(
            UPPER(TRIM(geolocation_state)),
            ''
        ) AS geo_state

    FROM geolocation

    WHERE regexp_full_match(
        TRIM(geolocation_zip_code_prefix),
        '[0-9]{5}'
    )
),

validated_geolocation AS (

    SELECT
        *,

        CASE
            WHEN latitude BETWEEN -90 AND 90
             AND longitude BETWEEN -180 AND 180
            THEN TRUE
            ELSE FALSE
        END AS valid_coordinates

    FROM normalized_geolocation
)

SELECT
    zip_code_prefix,

    COUNT(*) AS source_geo_rows,

    COUNT(*) FILTER (
        WHERE valid_coordinates
    ) AS valid_coordinate_rows,

    COUNT(DISTINCT geo_city) AS distinct_city_count,

    COUNT(DISTINCT geo_state) AS distinct_state_count,

    CASE
        WHEN COUNT(DISTINCT geo_city) = 1
         AND COUNT(DISTINCT geo_state) = 1
        THEN MIN(geo_city)
        ELSE NULL
    END AS geolocation_city,

    CASE
        WHEN COUNT(DISTINCT geo_state) = 1
        THEN MIN(geo_state)
        ELSE NULL
    END AS geolocation_state,

    CASE
        WHEN COUNT(DISTINCT geo_state) = 1
        THEN MEDIAN(latitude) FILTER (
            WHERE valid_coordinates
        )
        ELSE NULL
    END AS representative_latitude,

    CASE
        WHEN COUNT(DISTINCT geo_state) = 1
        THEN MEDIAN(longitude) FILTER (
            WHERE valid_coordinates
        )
        ELSE NULL
    END AS representative_longitude,

    COUNT(DISTINCT geo_city) > 1 AS city_conflict,

    COUNT(DISTINCT geo_state) > 1 AS state_conflict

FROM validated_geolocation

GROUP BY zip_code_prefix;