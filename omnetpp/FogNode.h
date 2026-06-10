//
// FogNode.h - Fog Computing Node for VANET Sybil Attack Detection
// Generates VDF challenges and classifies vehicles based on scores
//

#ifndef FOGNODE_H_
#define FOGNODE_H_

#include <omnetpp.h>
#include "messages_m.h"
#include <map>
#include <vector>
#include <string>
#include <cmath>
#include <sstream>

using namespace omnetpp;

namespace vanet {

// Record for tracking vehicle state and scores
struct VehicleRecord {
    std::string vehicleId;
    double posX, posY;
    double speed;
    simtime_t timestamp;
    double lastPosX, lastPosY;
    simtime_t lastTimestamp;
    std::string challengeHash;
    long expectedResponse;
    long receivedResponse;
    double responseTime;
    double vdfScore;
    double spatialScore;
    double suspicionScore;
    bool hasLastPosition;

    VehicleRecord()
        : posX(0), posY(0), speed(0), timestamp(0),
          lastPosX(0), lastPosY(0), lastTimestamp(0),
          expectedResponse(0), receivedResponse(0), responseTime(0),
          vdfScore(0), spatialScore(0), suspicionScore(0),
          hasLastPosition(false) {}
};

class FogNode : public cSimpleModule {
public:
    virtual void initialize() override;
    virtual void handleMessage(cMessage* msg) override;
    virtual void finish() override;

private:
    // FogNode parameters
    std::string fogId;
    double challengeInterval;
    int delayParameter;
    int modN;
    int currentNonce;
    simtime_t challengeTimestamp;

    // Vehicle records
    std::map<std::string, VehicleRecord> vehicleRecords;

    // Timers
    cMessage* challengeTimer;
    cMessage* classificationTimer;

    // Generate new nonce
    int generateNonce();

    // Compute challenge hash for a specific vehicle
    std::string computeChallengeHash(const std::string& vehicleId);

    // Compute expected VDF response
    long computeExpectedResponse(const std::string& challengeHash);

    // SHA-256 simulation (must match VehicleApp)
    std::string computeSHA256(const std::string& input);

    // VDF computation (must match VehicleApp)
    long computeVDF(const std::string& challengeHash, int t, int N);

    // Score calculations
    double computeVDFScore(double tActual, double tExpected);
    double computeSpatialScore(const VehicleRecord& record);
    double computeSuspicionScore(double vdfScore, double spatialScore);

    // Classification
    void performClassification();
    double computeThreshold();

    // RSA abstraction
    void encryptAndSend(cPacket* pkt, cGate* gate);
    void decryptReceived(cPacket* pkt);

    // Statistics
    int totalChallenges;
    int totalResponses;
    int sybilDetected;
    int genuineDetected;
};

} // namespace vanet

#endif
