
 // SPDX-License-Identifier: MIT
 pragma solidity ^0.8.20;

 contract CertificateRegistry {
     address public owner;

     struct Certificate {
         bytes32 fileHash;
         address issuer;
         uint256 issuedAt;
         bool revoked;
         bool exists;
     }

     mapping(string => Certificate) private certificates;

     event CertificateRegistered(
         string certificateId,
         bytes32 fileHash,
         address issuer,
         uint256 issuedAt
     );

     event CertificateRevoked(
         string certificateId,
         address revokedBy
     );

     modifier onlyOwner() {
         require(msg.sender == owner, "Only owner can perform this action");
         _;
     }

     constructor() {
         owner = msg.sender;
     }

     function registerCertificate(
         string memory certificateId,
         bytes32 fileHash
     ) external onlyOwner {
         require(bytes(certificateId).length > 0, "Certificate ID required");
         require(fileHash != bytes32(0), "File hash required");
         require(!certificates[certificateId].exists, "Certificate already exists");

         certificates[certificateId] = Certificate({
             fileHash: fileHash,
             issuer: msg.sender,
             issuedAt: block.timestamp,
             revoked: false,
             exists: true
         });

         emit CertificateRegistered(
             certificateId,
             fileHash,
             msg.sender,
             block.timestamp
         );
     }

     function verifyCertificate(
         string memory certificateId,
         bytes32 submittedHash
     ) external view returns (
         bool exists,
         bool hashMatches,
         bool revoked,
         address issuer,
         uint256 issuedAt
     ) {
         Certificate memory cert = certificates[certificateId];

         return (
             cert.exists,
             cert.exists && cert.fileHash == submittedHash,
             cert.revoked,
             cert.issuer,
             cert.issuedAt
         );
     }

     function revokeCertificate(
         string memory certificateId
     ) external onlyOwner {
         require(certificates[certificateId].exists, "Certificate not found");
         require(!certificates[certificateId].revoked, "Already revoked");

         certificates[certificateId].revoked = true;

         emit CertificateRevoked(certificateId, msg.sender);
     }
 }
