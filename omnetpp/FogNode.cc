//
// FogNode.cc - Fog Computing Node Implementation
// VANET Sybil Attack Detection using VDF and Spatial Scoring
// Generates challenges, verifies VDF responses, and classifies vehicles
//

#include "FogNode.h"

using namespace omnetpp;

namespace vanet {

Define_Module(FogNode);

void FogNode::initialize()
{
    // Read NED parameters
    fogId = par("fogId").stringValue();
    challengeInterval = par("challengeInterval").doubleValue();
    delayParameter = par("delayParameter").intValue();
    modN = par("modN").intValue();
    currentNonce = 0;
    challengeTimestamp = simTime();

    // Initialize statistics
    totalChallenges = 0;
    totalResponses = 0;
    sybilDetected = 0;
    genuineDetected = 0;

    // Initialize timers
    challengeTimer = new cMessage("challengeTimer");
    classificationTimer = new cMessage("classificationTimer");

    // Schedule first challenge after a short delay
    scheduleAt(simTime() + 5.0, challengeTimer);

    EV_INFO << "[FogNode] Initialized FogNode: " << fogId
            << " challengeInterval: " << challengeInterval
            << " delayParameter(t): " << delayParameter
            << " modN: " << modN << std::endl;
}

void FogNode::handleMessage(cMessage* msg)
{
    if (msg->isSelfMessage()) {
        if (msg == challengeTimer) {
            // Generate and send a new challenge
            currentNonce = generateNonce();
            challengeTimestamp = simTime();

            ChallengeMessage* challenge = new ChallengeMessage("VDFChallenge");
            challenge->setFogId(fogId.c_str());
            challenge->setTimestamp(challengeTimestamp);
            challenge->setNonce(currentNonce);
            challenge->setDelayParameter(delayParameter);
            challenge->setIsEncrypted(false);

            // Encrypt and send to RSU
            challenge->setIsEncrypted(true);

            EV_INFO << "[FogNode] " << fogId
                    << " generated challenge. Nonce: " << currentNonce
                    << " Timestamp: " << challengeTimestamp
                    << " t: " << delayParameter << std::endl;

            send(challenge, "rsuOut");
            totalChallenges++;

            // Schedule classification 8 seconds after challenge
            // (give vehicles time to respond)
            if (classificationTimer->isScheduled()) {
                cancelEvent(classificationTimer);
            }
            scheduleAt(simTime() + 8.0, classificationTimer);

            // Schedule next challenge
            scheduleAt(simTime() + challengeInterval, challengeTimer);
        }
        else if (msg == classificationTimer) {
            // Perform classification on all vehicles that responded
            performClassification();
        }
        return;
    }

    // Handle messages from RSU (via gate)
    if (msg->arrivedOn("rsuIn")) {
        VDFResponseMessage* vdfResponse = dynamic_cast<VDFResponseMessage*>(msg);
        if (vdfResponse) {
            // Decrypt the response
            decryptReceived(vdfResponse);

            std::string vehId = vdfResponse->getVehicleId();

            EV_INFO << "[FogNode] " << fogId
                    << " received VDF response from vehicle: " << vehId
                    << " Response: " << vdfResponse->getResponse()
                    << " ResponseTime: " << vdfResponse->getResponseTime()
                    << " Pos=(" << vdfResponse->getPosX() << "," << vdfResponse->getPosY() << ")"
                    << " Speed: " << vdfResponse->getSpeed() << std::endl;

            // Update or create vehicle record
            VehicleRecord& record = vehicleRecords[vehId];

            // Save previous position if we have one
            if (record.vehicleId == vehId && record.timestamp > 0) {
                record.lastPosX = record.posX;
                record.lastPosY = record.posY;
                record.lastTimestamp = record.timestamp;
                record.hasLastPosition = true;
            }

            record.vehicleId = vehId;
            record.posX = vdfResponse->getPosX();
            record.posY = vdfResponse->getPosY();
            record.speed = vdfResponse->getSpeed();
            record.timestamp = vdfResponse->getTimestamp();
            record.receivedResponse = vdfResponse->getResponse();
            record.responseTime = vdfResponse->getResponseTime();

            // Compute expected challenge hash for this vehicle
            record.challengeHash = computeChallengeHash(vehId);

            // Compute expected VDF response
            record.expectedResponse = computeExpectedResponse(record.challengeHash);

            // Compute VDF Score
            // VDF_Score = min(|t_actual - t_expected| / t_expected, 1)
            // t_expected is the delay parameter time
            // t_actual is approximated by response time
            double tExpected = static_cast<double>(delayParameter) * 0.01; // Expected computation time
            double tActual = record.responseTime;
            record.vdfScore = computeVDFScore(tActual, tExpected);

            // Also check if the VDF answer is correct
            if (record.receivedResponse != record.expectedResponse) {
                // Wrong answer gets maximum VDF score (most suspicious)
                record.vdfScore = 1.0;
                EV_INFO << "[FogNode] Vehicle " << vehId
                        << " VDF MISMATCH! Expected: " << record.expectedResponse
                        << " Received: " << record.receivedResponse << std::endl;
            }

            // Compute Spatial Score
            record.spatialScore = computeSpatialScore(record);

            // Compute Suspicion Score
            record.suspicionScore = computeSuspicionScore(record.vdfScore, record.spatialScore);

            EV_INFO << "[FogNode] Vehicle " << vehId
                    << " VDF_Score: " << record.vdfScore
                    << " Spatial_Score: " << record.spatialScore
                    << " Suspicion_Score: " << record.suspicionScore << std::endl;

            totalResponses++;
            delete msg;
            return;
        }

        VehicleBeacon* beacon = dynamic_cast<VehicleBeacon*>(msg);
        if (beacon) {
            decryptReceived(beacon);

            std::string vehId = beacon->getVehicleId();

            EV_INFO << "[FogNode] " << fogId
                    << " received beacon from vehicle: " << vehId
                    << " Pos=(" << beacon->getPosX() << "," << beacon->getPosY() << ")"
                    << " Speed: " << beacon->getSpeed() << std::endl;

            // Register initial vehicle position
            VehicleRecord& record = vehicleRecords[vehId];
            if (record.vehicleId.empty()) {
                record.vehicleId = vehId;
            }

            // Update position tracking
            if (record.timestamp > 0) {
                record.lastPosX = record.posX;
                record.lastPosY = record.posY;
                record.lastTimestamp = record.timestamp;
                record.hasLastPosition = true;
            }

            record.posX = beacon->getPosX();
            record.posY = beacon->getPosY();
            record.speed = beacon->getSpeed();
            record.timestamp = beacon->getTimestamp();

            delete msg;
            return;
        }

        EV_WARN << "[FogNode] " << fogId
                << " received unknown message: " << msg->getName() << std::endl;
        delete msg;
        return;
    }

    EV_WARN << "[FogNode] " << fogId
            << " received message from unknown gate: " << msg->getName() << std::endl;
    delete msg;
}

// ========== Nonce Generation ==========

int FogNode::generateNonce()
{
    // Generate a pseudo-random nonce for the challenge
    return intuniform(100000, 999999);
}

// ========== Challenge Hash Computation ==========

std::string FogNode::computeChallengeHash(const std::string& vehicleId)
{
    // x = SHA256(Fog_ID || Timestamp || Nonce || Vehicle_ID || t)
    // Must match VehicleApp's computation exactly
    std::stringstream inputStream;
    inputStream << fogId
                << challengeTimestamp.dbl()
                << currentNonce
                << vehicleId
                << delayParameter;
    return computeSHA256(inputStream.str());
}

// ========== Expected VDF Response ==========

long FogNode::computeExpectedResponse(const std::string& challengeHash)
{
    return computeVDF(challengeHash, delayParameter, modN);
}

// ========== SHA-256 Simulation (MUST match VehicleApp) ==========

std::string FogNode::computeSHA256(const std::string& input)
{
    // Simplified deterministic hash for simulation
    // MUST be identical to VehicleApp::computeSHA256
    unsigned long hash = 5381;
    for (char c : input) {
        hash = ((hash << 5) + hash) + static_cast<unsigned char>(c);
    }
    std::stringstream ss;
    ss << std::hex << (hash % 1000000007UL);
    return ss.str();
}

// ========== VDF Computation (MUST match VehicleApp) ==========

long FogNode::computeVDF(const std::string& challengeHash, int t, int N)
{
    // Convert hex hash string to integer mod N
    // MUST be identical to VehicleApp::computeVDF
    long x = 0;
    for (char c : challengeHash) {
        if (c >= '0' && c <= '9') {
            x = (x * 16 + (c - '0')) % N;
        } else if (c >= 'a' && c <= 'f') {
            x = (x * 16 + (c - 'a' + 10)) % N;
        } else if (c >= 'A' && c <= 'F') {
            x = (x * 16 + (c - 'A' + 10)) % N;
        }
    }

    // Ensure x is positive and non-zero
    if (x <= 0) x = 1;

    // Compute y = x^t mod N (sequential exponentiation)
    long y = x;
    for (int i = 1; i < t; i++) {
        y = (y * x) % N;
    }

    return y;
}

// ========== Score Calculations ==========

double FogNode::computeVDFScore(double tActual, double tExpected)
{
    // VDF_Score = min(|t_actual - t_expected| / t_expected, 1)
    if (tExpected <= 0) return 0;

    double diff = std::abs(tActual - tExpected);
    double score = diff / tExpected;

    return std::min(score, 1.0);
}

double FogNode::computeSpatialScore(const VehicleRecord& record)
{
    // Spatial_Score = min(|D_i - E_i| / E_i, 1)
    // D_i = sqrt((x1-x2)^2 + (y1-y2)^2) — actual distance between positions
    // E_i = Speed_i * Δt — expected distance based on speed and time

    if (!record.hasLastPosition) {
        // No previous position available, cannot compute spatial score
        // Return 0 (not suspicious from spatial perspective)
        return 0.0;
    }

    // Compute actual distance traveled
    double dx = record.posX - record.lastPosX;
    double dy = record.posY - record.lastPosY;
    double Di = std::sqrt(dx * dx + dy * dy);

    // Compute expected distance
    double deltaT = (record.timestamp - record.lastTimestamp).dbl();
    if (deltaT <= 0) return 0.0;

    double Ei = record.speed * deltaT;

    if (Ei <= 0) {
        // Vehicle reports zero speed
        if (Di > 1.0) {
            // But it moved — suspicious
            return 1.0;
        }
        return 0.0;
    }

    // Compute spatial error
    double error = std::abs(Di - Ei) / Ei;
    double score = std::min(error, 1.0);

    EV_INFO << "[FogNode] Spatial computation for " << record.vehicleId
            << ": D_i=" << Di << " E_i=" << Ei
            << " deltaT=" << deltaT
            << " error=" << error
            << " score=" << score << std::endl;

    return score;
}

double FogNode::computeSuspicionScore(double vdfScore, double spatialScore)
{
    // Suspicion_Score = 0.5 * VDF_Score + 0.5 * Spatial_Score
    return 0.5 * vdfScore + 0.5 * spatialScore;
}

// ========== Classification ==========

double FogNode::computeThreshold()
{
    // Threshold = average of all suspicion scores
    if (vehicleRecords.empty()) return 0.0;

    double sum = 0.0;
    int count = 0;

    for (const auto& pair : vehicleRecords) {
        if (pair.second.suspicionScore > 0 || pair.second.receivedResponse != 0) {
            sum += pair.second.suspicionScore;
            count++;
        }
    }

    if (count == 0) return 0.0;
    return sum / count;
}

void FogNode::performClassification()
{
    if (vehicleRecords.empty()) {
        EV_INFO << "[FogNode] " << fogId
                << " no vehicles to classify" << std::endl;
        return;
    }

    // Compute threshold = average of all suspicion scores
    double threshold = computeThreshold();

    // Update the threshold parameter
    par("threshold").setDoubleValue(threshold);

    EV_INFO << "[FogNode] " << fogId
            << " ========== CLASSIFICATION RESULTS ==========" << std::endl;
    EV_INFO << "[FogNode] " << fogId
            << " Threshold: " << threshold
            << " Vehicles: " << vehicleRecords.size() << std::endl;

    int sybilCount = 0;
    int genuineCount = 0;

    for (auto& pair : vehicleRecords) {
        VehicleRecord& record = pair.second;

        // Skip vehicles that haven't responded yet
        if (record.receivedResponse == 0 && record.responseTime == 0) {
            continue;
        }

        std::string classification;
        if (record.suspicionScore > threshold) {
            classification = "SYBIL";
            sybilCount++;
        } else {
            classification = "GENUINE";
            genuineCount++;
        }

        EV_INFO << "[FogNode] Vehicle: " << record.vehicleId
                << " | VDF_Score: " << record.vdfScore
                << " | Spatial_Score: " << record.spatialScore
                << " | Suspicion_Score: " << record.suspicionScore
                << " | Classification: " << classification << std::endl;

        // Send classification message to vehicle via RSU
        ClassificationMessage* classMsg = new ClassificationMessage("Classification");
        classMsg->setVehicleId(record.vehicleId.c_str());
        classMsg->setSuspicionScore(record.suspicionScore);
        classMsg->setClassification(classification.c_str());
        classMsg->setIsEncrypted(false);

        // Encrypt and send to RSU
        classMsg->setIsEncrypted(true);
        send(classMsg, "rsuOut");
    }

    sybilDetected += sybilCount;
    genuineDetected += genuineCount;

    EV_INFO << "[FogNode] " << fogId
            << " Classification complete. Sybil: " << sybilCount
            << " Genuine: " << genuineCount
            << " Threshold: " << threshold << std::endl;
    EV_INFO << "[FogNode] " << fogId
            << " =============================================" << std::endl;
}

// ========== RSA Abstraction ==========

void FogNode::encryptAndSend(cPacket* pkt, cGate* gate)
{
    // RSA abstraction: mark as encrypted and send
    EV_INFO << "[FogNode] " << fogId
            << " encrypting packet: " << pkt->getName() << std::endl;

    ChallengeMessage* challenge = dynamic_cast<ChallengeMessage*>(pkt);
    if (challenge) challenge->setIsEncrypted(true);

    ClassificationMessage* classification = dynamic_cast<ClassificationMessage*>(pkt);
    if (classification) classification->setIsEncrypted(true);

    send(pkt, gate);
}

void FogNode::decryptReceived(cPacket* pkt)
{
    // RSA abstraction: mark as decrypted
    EV_INFO << "[FogNode] " << fogId
            << " decrypting packet: " << pkt->getName() << std::endl;

    VDFResponseMessage* response = dynamic_cast<VDFResponseMessage*>(pkt);
    if (response) response->setIsEncrypted(false);

    VehicleBeacon* beacon = dynamic_cast<VehicleBeacon*>(pkt);
    if (beacon) beacon->setIsEncrypted(false);
}

void FogNode::finish()
{
    // Record statistics
    recordScalar("totalChallenges", totalChallenges);
    recordScalar("totalResponses", totalResponses);
    recordScalar("sybilDetected", sybilDetected);
    recordScalar("genuineDetected", genuineDetected);
    recordScalar("finalThreshold", par("threshold").doubleValue());

    // Log final summary
    EV_INFO << "[FogNode] " << fogId << " ===== FINAL SUMMARY =====" << std::endl;
    EV_INFO << "[FogNode] Total Challenges Issued: " << totalChallenges << std::endl;
    EV_INFO << "[FogNode] Total Responses Received: " << totalResponses << std::endl;
    EV_INFO << "[FogNode] Total Sybil Detected: " << sybilDetected << std::endl;
    EV_INFO << "[FogNode] Total Genuine Detected: " << genuineDetected << std::endl;
    EV_INFO << "[FogNode] Final Threshold: " << par("threshold").doubleValue() << std::endl;

    // Log all vehicle records
    EV_INFO << "[FogNode] ===== VEHICLE RECORDS =====" << std::endl;
    for (const auto& pair : vehicleRecords) {
        const VehicleRecord& r = pair.second;
        EV_INFO << "[FogNode] Vehicle: " << r.vehicleId
                << " VDF=" << r.vdfScore
                << " Spatial=" << r.spatialScore
                << " SS=" << r.suspicionScore
                << " Pos=(" << r.posX << "," << r.posY << ")"
                << " Speed=" << r.speed << std::endl;
    }

    // Cancel and delete timers
    cancelAndDelete(challengeTimer);
    cancelAndDelete(classificationTimer);
}

} // namespace vanet
