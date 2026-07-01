package com.aimod.plugin.api.models;

/**
 * Player information for API requests.
 * This class represents a player with their UUID and name.
 */
public class Player {
    private String uuid;
    private String name;
    private Integer timeOnServerMinutes; // Optional field

    /**
     * Default constructor for JSON serialization.
     */
    public Player() {
    }

    /**
     * Constructor with UUID and name.
     *
     * @param uuid Player's unique identifier
     * @param name Player's display name
     */
    public Player(String uuid, String name) {
        this.uuid = uuid;
        this.name = name;
        this.timeOnServerMinutes = null;
    }

    /**
     * Constructor with all fields.
     *
     * @param uuid Player's unique identifier
     * @param name Player's display name
     * @param timeOnServerMinutes Minutes player has been on server
     */
    public Player(String uuid, String name, Integer timeOnServerMinutes) {
        this.uuid = uuid;
        this.name = name;
        this.timeOnServerMinutes = timeOnServerMinutes;
    }

    // Getters and Setters

    public String getUuid() {
        return uuid;
    }

    public void setUuid(String uuid) {
        this.uuid = uuid;
    }

    public String getName() {
        return name;
    }

    public void setName(String name) {
        this.name = name;
    }

    public Integer getTimeOnServerMinutes() {
        return timeOnServerMinutes;
    }

    public void setTimeOnServerMinutes(Integer timeOnServerMinutes) {
        this.timeOnServerMinutes = timeOnServerMinutes;
    }

    @Override
    public String toString() {
        return "Player{" +
                "uuid='" + uuid + '\'' +
                ", name='" + name + '\'' +
                ", timeOnServerMinutes=" + timeOnServerMinutes +
                '}';
    }
}
