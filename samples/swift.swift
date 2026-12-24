import SwiftUI

struct Track: Identifiable {
    let id: UUID
    var title: String
    var seconds: Int
}

protocol Player {
    func play(_ track: Track)
}

enum Repeat {
    case off
    case one
}

struct TrackList: View {
    @State private var search = ""
    let tracks: [Track]

    var body: some View {
        List(tracks) { track in
            Text(track.title)
        }
    }

    init(tracks: [Track]) {
        self.tracks = tracks
    }

    private func matches(_ track: Track) -> Bool {
        guard !search.isEmpty else {
            return true
        }
        return track.title.contains(search)
    }
}
